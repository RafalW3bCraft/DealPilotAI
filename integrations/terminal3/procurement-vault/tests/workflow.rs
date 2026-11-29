// Synthetic identities/quotes, native host harness only. No live TEE or adoption.
use dealpilot_procurement_vault::{dispatch, Context, Host, HostError};
use serde_json::{json, Value};
use std::collections::BTreeMap;

struct Memory {
    context: Context,
    rows: BTreeMap<Vec<u8>, Vec<u8>>,
    fail: bool,
}
impl Host for Memory {
    fn context(&self) -> Context {
        self.context.clone()
    }
    fn get(&self, key: &[u8]) -> Result<Option<Vec<u8>>, HostError> {
        if self.fail {
            Err(HostError)
        } else {
            Ok(self.rows.get(key).cloned())
        }
    }
    fn put(&mut self, key: &[u8], value: &[u8]) -> Result<(), HostError> {
        if self.fail {
            Err(HostError)
        } else {
            self.rows.insert(key.to_vec(), value.to_vec());
            Ok(())
        }
    }
    fn delete(&mut self, key: &[u8]) -> Result<bool, HostError> {
        if self.fail {
            Err(HostError)
        } else {
            Ok(self.rows.remove(key).is_some())
        }
    }
}
fn owner() -> Memory {
    Memory {
        context: Context {
            subject: Some(vec![1; 20]),
            actor: Some(vec![1; 20]),
            delegated: false,
            functions: vec![],
            now: 2_000_000_000,
        },
        rows: BTreeMap::new(),
        fail: false,
    }
}
fn policy() -> Value {
    json!({"quote":{"commitment":"a".repeat(64),"total_minor":1250,"currency":"USD"},"max_total_minor":1500,"agent_did":format!("did:t3n:{}","02".repeat(20)),"valid_from_secs":2_000_000_000u64,"valid_until_secs":2_000_000_300u64})
}
fn request() -> Value {
    json!({"quote_commitment":"a".repeat(64)})
}
fn call(host: &mut Memory, op: &str, value: Value) -> Result<Value, &'static str> {
    dispatch(host, op, &serde_json::to_vec(&value).unwrap())
        .map(|b| serde_json::from_slice(&b).unwrap())
}
fn delegated(h: &mut Memory) {
    h.context.actor = Some(vec![2; 20]);
    h.context.delegated = true;
    h.context.functions = vec!["check".into()];
}

#[test]
fn useful_owner_store_agent_check_owner_forget_flow() {
    let mut h = owner();
    assert_eq!(
        call(&mut h, "store", policy()).unwrap(),
        json!({"stored":true})
    );
    delegated(&mut h);
    let result = call(&mut h, "check", request()).unwrap();
    assert_eq!(
        result,
        json!({"allowed":true,"quote_commitment":"a".repeat(64)})
    );
    assert!(!result.to_string().contains("1500"));
    h.context = owner().context;
    assert_eq!(
        call(&mut h, "forget", request()).unwrap(),
        json!({"deleted":true})
    );
    delegated(&mut h);
    assert!(call(&mut h, "check", request()).is_err());
}
#[test]
fn over_budget_is_false_without_disclosing_limit() {
    let mut h = owner();
    let mut p = policy();
    p["max_total_minor"] = json!(1200);
    call(&mut h, "store", p).unwrap();
    delegated(&mut h);
    assert_eq!(call(&mut h, "check", request()).unwrap()["allowed"], false);
}
#[test]
fn check_is_repeatable_readonly_and_never_a_payment() {
    let mut h = owner();
    call(&mut h, "store", policy()).unwrap();
    let before = h.rows.clone();
    delegated(&mut h);
    let first = call(&mut h, "check", request()).unwrap();
    assert_eq!(first, call(&mut h, "check", request()).unwrap());
    assert_eq!(before, h.rows);
    assert_eq!(first.as_object().unwrap().len(), 2);
}
#[test]
fn agent_cannot_store_or_forget_even_if_broad_grant_is_present() {
    for op in ["store", "forget"] {
        let mut h = owner();
        call(&mut h, "store", policy()).unwrap();
        let before = h.rows.clone();
        delegated(&mut h);
        h.context.functions.push(op.into());
        assert!(call(&mut h, op, if op == "store" { policy() } else { request() }).is_err());
        assert_eq!(before, h.rows);
    }
}
#[test]
fn another_subject_cannot_read_a_policy() {
    let mut h = owner();
    call(&mut h, "store", policy()).unwrap();
    delegated(&mut h);
    h.context.subject = Some(vec![3; 20]);
    assert!(call(&mut h, "check", request()).is_err());
}
#[test]
fn only_pinned_agent_may_check() {
    let mut h = owner();
    call(&mut h, "store", policy()).unwrap();
    delegated(&mut h);
    h.context.actor = Some(vec![3; 20]);
    assert!(call(&mut h, "check", request()).is_err());
}
#[test]
fn absent_wildcard_and_broad_delegated_functions_are_denied() {
    for functions in [
        vec![],
        vec!["*".into()],
        vec!["check".into(), "store".into()],
    ] {
        let mut h = owner();
        call(&mut h, "store", policy()).unwrap();
        delegated(&mut h);
        h.context.functions = functions;
        assert!(call(&mut h, "check", request()).is_err());
    }
}
#[test]
fn malformed_or_inconsistent_host_identity_is_denied() {
    for field in 0..5 {
        let mut h = owner();
        match field {
            0 => h.context.subject = None,
            1 => h.context.actor = None,
            2 => h.context.subject = Some(vec![1; 19]),
            3 => h.context.actor = Some(vec![2; 20]),
            _ => h.context.delegated = true,
        };
        assert!(call(&mut h, "store", policy()).is_err());
    }
}
#[test]
fn expiry_and_not_yet_valid_checks_use_host_time() {
    for now in [1_999_999_999, 2_000_000_300, 2_000_000_301] {
        let mut h = owner();
        call(&mut h, "store", policy()).unwrap();
        delegated(&mut h);
        h.context.now = now;
        assert!(call(&mut h, "check", request()).is_err());
    }
}
#[test]
fn exact_quote_binding_prevents_arbitrary_price_queries() {
    let mut h = owner();
    call(&mut h, "store", policy()).unwrap();
    delegated(&mut h);
    for req in [
        json!({"quote_commitment":"b".repeat(64)}),
        json!({"quote_commitment":"a".repeat(64),"total_minor":1}),
        json!({"quote_commitment":"a".repeat(64),"max_total_minor":2000}),
        json!({"quote_commitment":"a".repeat(64),"subject":"other"}),
    ] {
        assert!(call(&mut h, "check", req).is_err());
    }
}
#[test]
fn identical_store_is_idempotent_and_conflicting_policy_is_not_overwritten() {
    let mut h = owner();
    call(&mut h, "store", policy()).unwrap();
    let before = h.rows.clone();
    call(&mut h, "store", policy()).unwrap();
    let mut p = policy();
    p["max_total_minor"] = json!(1501);
    assert!(call(&mut h, "store", p).is_err());
    assert_eq!(before, h.rows);
}
#[test]
fn policy_validation_rejects_invalid_types_unknowns_amounts_and_windows() {
    for (field, value) in [
        ("max_total_minor", json!(-1)),
        ("max_total_minor", json!(1.25)),
        ("max_total_minor", json!(true)),
        ("max_total_minor", json!(1_000_000_000_001u64)),
        ("agent_did", json!("invalid")),
        ("valid_until_secs", json!(2_000_003_601u64)),
        ("valid_until_secs", json!(2_000_000_000u64)),
        ("valid_from_secs", json!(2_000_000_001u64)),
        ("unexpected", json!("sensitive-value")),
    ] {
        let mut h = owner();
        let mut p = policy();
        p[field] = value;
        assert!(call(&mut h, "store", p).is_err(), "{field}");
        assert!(h.rows.is_empty());
    }
}
#[test]
fn quote_validation_rejects_noncanonical_commitment_currency_and_zero_total() {
    for (field, value) in [
        ("commitment", json!("A".repeat(64))),
        ("commitment", json!("a".repeat(63))),
        ("currency", json!("usd")),
        ("currency", json!("XYZ")),
        ("total_minor", json!(0)),
        ("total_minor", json!(1_000_000_000_001u64)),
        ("untrusted", json!(123)),
    ] {
        let mut h = owner();
        let mut p = policy();
        p["quote"][field] = value;
        assert!(call(&mut h, "store", p).is_err());
        assert!(h.rows.is_empty());
    }
}
#[test]
fn anonymous_corrupt_storage_and_host_failures_fail_closed() {
    let mut h = owner();
    call(&mut h, "store", policy()).unwrap();
    for v in h.rows.values_mut() {
        *v = b"not JSON secret".to_vec();
    }
    delegated(&mut h);
    assert_eq!(
        call(&mut h, "check", request()).unwrap_err(),
        "Policy unavailable"
    );
    h.fail = true;
    assert_eq!(
        call(&mut h, "check", request()).unwrap_err(),
        "Storage unavailable"
    );
}
#[test]
fn large_duplicate_and_malformed_json_fail_without_echoing_values() {
    let mut h = owner();
    for bytes in [
        vec![b'a'; 4097],
        br#"{"quote_commitment":"x","quote_commitment":"y"}"#.to_vec(),
        b"secret-invalid-json".to_vec(),
    ] {
        let e = dispatch(&mut h, "check", &bytes).unwrap_err();
        assert!(!e.contains("secret"));
    }
    assert!(h.rows.is_empty());
}
#[test]
fn owner_self_check_and_absent_forget_are_safe() {
    let mut h = owner();
    assert_eq!(call(&mut h, "forget", request()).unwrap()["deleted"], false);
    call(&mut h, "store", policy()).unwrap();
    assert_eq!(call(&mut h, "check", request()).unwrap()["allowed"], true);
    assert!(call(&mut h, "transfer", request()).is_err());
}
