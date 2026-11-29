// Adapted from Terminal 3 agent-vault-starter, Apache-2.0; see NOTICE.
// Changed for DealPilotAI: fixed-quote procurement policy, pinned agent,
// strict functions, no personal-record queries, no HTTP or logging import.
use serde::{Deserialize, Serialize};
use serde_json::json;

#[derive(Clone)]
pub struct Context {
    pub subject: Option<Vec<u8>>,
    pub actor: Option<Vec<u8>>,
    pub delegated: bool,
    pub functions: Vec<String>,
    pub now: u64,
}

#[derive(Debug)]
pub struct HostError;

pub trait Host {
    fn context(&self) -> Context;
    fn get(&self, key: &[u8]) -> Result<Option<Vec<u8>>, HostError>;
    fn put(&mut self, key: &[u8], value: &[u8]) -> Result<(), HostError>;
    fn delete(&mut self, key: &[u8]) -> Result<bool, HostError>;
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Quote {
    commitment: String,
    total_minor: u64,
    currency: String,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Policy {
    quote: Quote,
    max_total_minor: u64,
    agent_did: String,
    valid_from_secs: u64,
    valid_until_secs: u64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    quote_commitment: String,
}

const MAX_MONEY: u64 = 1_000_000_000_000;
fn decode_hex(value: &str, len: usize) -> Result<Vec<u8>, &'static str> {
    if value.len() != len * 2
        || !value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    {
        return Err("Invalid input");
    }
    hex::decode(value).map_err(|_| "Invalid input")
}

fn validate(policy: &Policy) -> Result<Vec<u8>, &'static str> {
    decode_hex(&policy.quote.commitment, 32)?;
    if policy.quote.total_minor == 0
        || policy.quote.total_minor > MAX_MONEY
        || policy.max_total_minor > MAX_MONEY
        || !["USD", "EUR", "GBP", "INR"].contains(&policy.quote.currency.as_str())
        || policy
            .valid_until_secs
            .checked_sub(policy.valid_from_secs)
            .filter(|d| *d > 0 && *d <= 3600)
            .is_none()
    {
        return Err("Invalid input");
    }
    decode_hex(
        policy
            .agent_did
            .strip_prefix("did:t3n:")
            .ok_or("Invalid input")?,
        20,
    )
}

fn identity(ctx: &Context) -> Result<&[u8], &'static str> {
    let subject = ctx
        .subject
        .as_deref()
        .filter(|s| s.len() == 20)
        .ok_or("Caller denied")?;
    let actor = ctx
        .actor
        .as_deref()
        .filter(|s| s.len() == 20)
        .ok_or("Caller denied")?;
    if ctx.delegated != (subject != actor) {
        return Err("Caller denied");
    }
    Ok(subject)
}

fn key(subject: &[u8], commitment: &str) -> Result<Vec<u8>, &'static str> {
    let mut value = subject.to_vec();
    value.extend(decode_hex(commitment, 32)?);
    Ok(value)
}

fn active(policy: &Policy, now: u64) -> Result<(), &'static str> {
    if now < policy.valid_from_secs || now >= policy.valid_until_secs {
        return Err("Policy unavailable");
    }
    Ok(())
}

/// Host context comes ONLY from tenant-context; no caller-supplied context/subject.
/// Result is advice eligibility for a fixed quote, never financial authorization.
pub fn dispatch(
    host: &mut impl Host,
    operation: &str,
    input: &[u8],
) -> Result<Vec<u8>, &'static str> {
    if input.is_empty() || input.len() > 4096 {
        return Err("Invalid input");
    }
    let ctx = host.context();
    let subject = identity(&ctx)?;
    let value = match operation {
        "store" => {
            if ctx.delegated {
                return Err("Caller denied");
            }
            let policy: Policy = serde_json::from_slice(input).map_err(|_| "Invalid input")?;
            validate(&policy)?;
            active(&policy, ctx.now)?;
            let key = key(subject, &policy.quote.commitment)?;
            let encoded = serde_json::to_vec(&policy).map_err(|_| "Invalid input")?;
            if let Some(existing) = host.get(&key).map_err(|_| "Storage unavailable")? {
                if existing != encoded {
                    return Err("Policy conflict");
                }
            } else {
                host.put(&key, &encoded)
                    .map_err(|_| "Storage unavailable")?;
            }
            json!({"stored": true})
        }
        "check" => {
            if ctx.delegated && ctx.functions != ["check"] {
                return Err("Caller denied");
            }
            let request: Request = serde_json::from_slice(input).map_err(|_| "Invalid input")?;
            let key = key(subject, &request.quote_commitment)?;
            let bytes = host
                .get(&key)
                .map_err(|_| "Storage unavailable")?
                .ok_or("Policy unavailable")?;
            if bytes.len() > 4096 {
                return Err("Policy unavailable");
            }
            let policy: Policy =
                serde_json::from_slice(&bytes).map_err(|_| "Policy unavailable")?;
            let agent = validate(&policy).map_err(|_| "Policy unavailable")?;
            active(&policy, ctx.now)?;
            if policy.quote.commitment != request.quote_commitment {
                return Err("Policy unavailable");
            }
            if ctx.delegated && ctx.actor.as_deref() != Some(agent.as_slice()) {
                return Err("Caller denied");
            }
            json!({"allowed": policy.quote.total_minor <= policy.max_total_minor,
                   "quote_commitment": request.quote_commitment})
        }
        "forget" => {
            if ctx.delegated {
                return Err("Caller denied");
            }
            let request: Request = serde_json::from_slice(input).map_err(|_| "Invalid input")?;
            let key = key(subject, &request.quote_commitment)?;
            json!({"deleted": host.delete(&key).map_err(|_| "Storage unavailable")?})
        }
        _ => return Err("Operation denied"),
    };
    serde_json::to_vec(&value).map_err(|_| "Response unavailable")
}

#[cfg(target_arch = "wasm32")]
mod guest {
    use super::{dispatch, Context, Host, HostError};
    wit_bindgen::generate!({ world: "procurement-vault", path: "wit", generate_all });
    use exports::z::dealpilot_procurement::contracts::{GenericInput, Guest};
    use host::interfaces::kv_store;
    use host::tenant::tenant_context as tenant;

    struct Runtime;
    fn map() -> String {
        format!("z:{}:procurement-policy", hex::encode(tenant::tenant_did()))
    }
    impl Host for Runtime {
        fn context(&self) -> Context {
            Context {
                subject: tenant::calling_user_did(),
                actor: tenant::authenticated_did(),
                delegated: tenant::is_delegated(),
                functions: tenant::delegated_functions(),
                now: tenant::cluster_timestamp_secs(),
            }
        }
        fn get(&self, key: &[u8]) -> Result<Option<Vec<u8>>, HostError> {
            kv_store::get(&map(), key).map_err(|_| HostError)
        }
        fn put(&mut self, key: &[u8], value: &[u8]) -> Result<(), HostError> {
            kv_store::put(&map(), key, value).map_err(|_| HostError)
        }
        fn delete(&mut self, key: &[u8]) -> Result<bool, HostError> {
            kv_store::delete(&map(), key).map_err(|_| HostError)
        }
    }
    fn run(operation: &str, req: GenericInput) -> Result<Vec<u8>, String> {
        // req.context and user_profile are untrusted and deliberately unused.
        dispatch(
            &mut Runtime,
            operation,
            req.input.as_deref().unwrap_or_default(),
        )
        .map_err(str::to_string)
    }
    struct Component;
    impl Guest for Component {
        fn store(req: GenericInput) -> Result<Vec<u8>, String> {
            run("store", req)
        }
        fn check(req: GenericInput) -> Result<Vec<u8>, String> {
            run("check", req)
        }
        fn forget(req: GenericInput) -> Result<Vec<u8>, String> {
            run("forget", req)
        }
    }
    export!(Component);
}
