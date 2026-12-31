#!/usr/bin/env node
// Offline QDayInvoicePayments deployment planner for Aevum Testnet.
// Compiles the original contract, estimates create gas on a disposable local EDR
// chain with the published token code present, and prints an UNSIGNED plan.
// Never reads private keys, never opens a wallet, never broadcasts.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');
const ROOT = path.resolve(__dirname, '..');
const PKG = path.join(ROOT, 'integrations/aevum/package.json');
const CONTRACT = path.join(ROOT, 'integrations/aevum/contracts/QDayInvoicePayments.sol');
const ARTIFACT_DIR = path.join(ROOT, 'integrations/aevum/artifacts');
const requireTools = createRequire(PKG);
const solc = requireTools('solc');
const { ethers } = requireTools('ethers');

const TUSD8 = '0x456569838f1d43009A91ebA4263147Afd7233483';
const CHAIN_ID = 44005n;
const OFFICIAL_RPC = 'https://rpc-test.qday.info';
const EXPLORER = 'https://explorer-test.qday.info';
const GAS_PRICE_WEI = 1_000_000_000n; // 1 gwei; replace after a fresh read-only eth_gasPrice
const SAFETY_BUFFER_BPS = 12000n; // 20% headroom over estimated create gas

function compile() {
  const source = fs.readFileSync(CONTRACT, 'utf8');
  // Minimal ERC-20 shell so local estimation sees nonzero token code at TUSD8.
  const mock = `// SPDX-License-Identifier: MIT
pragma solidity 0.8.39;
contract PlaceholderToken {
  function balanceOf(address) external pure returns (uint256) { return 0; }
  function transferFrom(address,address,uint256) external pure returns (bool) { return true; }
}`;
  const input = {
    language: 'Solidity',
    sources: {
      'QDayInvoicePayments.sol': { content: source },
      'PlaceholderToken.sol': { content: mock },
    },
    settings: {
      evmVersion: 'shanghai',
      optimizer: { enabled: true, runs: 200 },
      outputSelection: { '*': { '*': ['abi', 'evm.bytecode.object', 'evm.deployedBytecode.object'] } },
    },
  };
  const out = JSON.parse(solc.compile(JSON.stringify(input), {
    import(name) {
      const target = path.resolve(ROOT, 'integrations/aevum/node_modules', name);
      const root = path.resolve(ROOT, 'integrations/aevum/node_modules') + path.sep;
      if (!target.startsWith(root)) return { error: 'Import outside pinned dependencies' };
      try { return { contents: fs.readFileSync(target, 'utf8') }; }
      catch (error) { return { error: error.message }; }
    },
  }));
  const errors = (out.errors || []).filter((entry) => entry.severity === 'error');
  if (errors.length) throw new Error(errors.map((entry) => entry.formattedMessage).join('\n'));
  const artifact = out.contracts['QDayInvoicePayments.sol'].QDayInvoicePayments;
  const token = out.contracts['PlaceholderToken.sol'].PlaceholderToken;
  assert.ok(artifact.evm.bytecode.object && artifact.evm.deployedBytecode.object);
  return { artifact, tokenRuntime: token.evm.deployedBytecode.object, compiler: solc.version() };
}

async function estimateCreateGas(artifact, tokenRuntime) {
  const localEvm = require(path.join(ROOT, 'tests/support/local_evm.cjs'));
  const conn = await localEvm(requireTools, ethers, { chainId: CHAIN_ID, accountCount: 1 });
  try {
    const rpc = (method, params = []) => conn.provider.request({ method, params });
    await rpc('hardhat_setCode', [TUSD8, '0x' + tokenRuntime]);
    const provider = new ethers.BrowserProvider(conn.provider, undefined, { cacheTimeout: -1 });
    const deployer = await provider.getSigner(0);
    const factory = new ethers.ContractFactory(artifact.abi, artifact.evm.bytecode.object, deployer);
    const tx = await factory.getDeployTransaction();
    const gas = await rpc('eth_estimateGas', [{
      from: await deployer.getAddress(),
      data: tx.data,
    }]);
    return BigInt(gas);
  } finally {
    await conn.close();
  }
}

function writeArtifact(artifact, runtimeSha256, creationSha256) {
  fs.mkdirSync(ARTIFACT_DIR, { recursive: true });
  const target = path.join(ARTIFACT_DIR, 'QDayInvoicePayments.json');
  const payload = {
    contract: 'QDayInvoicePayments',
    chain_id: Number(CHAIN_ID),
    compiler: solc.version(),
    optimizer: { enabled: true, runs: 200 },
    evmVersion: 'shanghai',
    abi: artifact.abi,
    bytecode: '0x' + artifact.evm.bytecode.object,
    deployedBytecode: '0x' + artifact.evm.deployedBytecode.object,
    creation_sha256: creationSha256,
    runtime_sha256: runtimeSha256,
    broadcast: false,
    note: 'Local reproducible build artifact only. Not a deployed Aevum address.',
  };
  fs.writeFileSync(target, JSON.stringify(payload, null, 2) + '\n');
  return target;
}

async function main() {
  const args = new Set(process.argv.slice(2));
  if (args.has('--broadcast') || args.has('--send') || args.has('--deploy')) {
    throw new Error('Broadcast/deploy flags are refused; this planner is unsigned and offline only');
  }
  const { artifact, tokenRuntime, compiler } = compile();
  const creation = artifact.evm.bytecode.object;
  const runtime = artifact.evm.deployedBytecode.object;
  const creationSha256 = createHash('sha256').update(Buffer.from(creation, 'hex')).digest('hex');
  const runtimeSha256 = createHash('sha256').update(Buffer.from(runtime, 'hex')).digest('hex');
  const estimatedGas = await estimateCreateGas(artifact, tokenRuntime);
  const gasLimit = (estimatedGas * SAFETY_BUFFER_BPS) / 10000n;
  const maxFeeWei = gasLimit * GAS_PRICE_WEI;
  const artifactPath = writeArtifact(artifact, runtimeSha256, creationSha256);
  const plan = {
    version: 1,
    purpose: 'unsigned_aevum_router_deployment_plan',
    broadcast: false,
    network: {
      name: 'Aevum Testnet',
      chain_id: Number(CHAIN_ID),
      chain_id_hex: '0xabe5',
      rpc: OFFICIAL_RPC,
      explorer: EXPLORER,
      token: { address: TUSD8, symbol: 'tUSD8', decimals: 6 },
    },
    contract: {
      name: 'QDayInvoicePayments',
      source: 'integrations/aevum/contracts/QDayInvoicePayments.sol',
      compiler,
      optimizer: { enabled: true, runs: 200 },
      evm_version: 'shanghai',
      creation_bytecode_bytes: creation.length / 2,
      deployed_bytecode_bytes: runtime.length / 2,
      creation_sha256: creationSha256,
      runtime_sha256: runtimeSha256,
      artifact: path.relative(ROOT, artifactPath),
    },
    gas: {
      estimated_create_gas: estimatedGas.toString(),
      recommended_gas_limit: gasLimit.toString(),
      assumed_gas_price_wei: GAS_PRICE_WEI.toString(),
      assumed_gas_price_gwei: '1',
      bounded_max_fee_wei: maxFeeWei.toString(),
      bounded_max_fee_tqday: (Number(maxFeeWei) / 1e18).toFixed(8),
      note: 'Gas estimate is from a disposable local EDR create with placeholder token code at tUSD8. Re-check eth_gasPrice read-only before operator signing. Buyer wallet historically holds 1 tQDAY; keep deployment under 0.05 tQDAY unless a fresh observation requires more.',
    },
    operator_steps: [
      'Confirm authentic merchant offering, distinct recipient PUBLIC address, and integer tUSD8 unit_amount.',
      'Use a dedicated deployer EOA that is NOT the merchant recipient unless explicitly intended; never paste a private key into this repository or any server.',
      'In MetaMask (or equivalent), select Aevum Testnet chain 44005 / 0xabe5 and the official RPC.',
      'Deploy ONLY the creation bytecode from the written artifact with the recommended gas limit; constructor has no arguments.',
      'After mining, record the contract address, create tx hash, block number, and independently recompute runtime_sha256 from eth_getCode.',
      'Confirm token runtime SHA256 of published tUSD8 at the receipt block and latest before building a checkout manifest.',
      'Do not enable ENABLE_QDAY_TESTNET_CHECKOUT until manifest, migrations, roles, and activation review are approved.',
    ],
    refusals: [
      'No automatic broadcast',
      'No server-held wallet secrets',
      'No public checkout flag flip',
      'No fabricated physical inventory',
    ],
  };
  process.stdout.write(JSON.stringify(plan, null, 2) + '\n');
}

if (require.main === module) {
  main().catch((error) => {
    console.error(error && error.stack ? error.stack : error);
    process.exitCode = 1;
  });
}

module.exports = { compile, estimateCreateGas, writeArtifact, TUSD8, CHAIN_ID, GAS_PRICE_WEI };
