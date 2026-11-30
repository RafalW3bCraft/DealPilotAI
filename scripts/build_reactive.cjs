#!/usr/bin/env node
// Offline compilation only: no dotenv, account, wallet, RPC or EVM provider.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { execFileSync } = require('node:child_process');
const { createRequire } = require('node:module');

const ROOT = path.resolve(__dirname, '..');
const REVISION = '3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8';
const COMPILER = '0.8.39+commit.ce47f2c8.Emscripten.clang';
const FILES = ['PriceGuardCallback.sol', 'PriceGuardOrigin.sol', 'PriceGuardReactive.sol'];
const sha256 = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

function noSymlinks(target) {
  const absolute = path.resolve(target);
  let current = path.parse(absolute).root;
  for (const component of absolute.slice(current.length).split(path.sep).filter(Boolean)) {
    current = path.join(current, component);
    if (fs.lstatSync(current).isSymbolicLink()) throw Error('Symlink paths are not allowed');
  }
  return absolute;
}

function readFile(target, maximum = 1048576) {
  noSymlinks(target);
  const fd = fs.openSync(target, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW);
  try {
    const stat = fs.fstatSync(fd);
    if (!stat.isFile() || stat.size > maximum) throw Error('Bounded regular source file required');
    return fs.readFileSync(fd);
  } finally { fs.closeSync(fd); }
}

function git(library, ...args) {
  return execFileSync('git', ['--no-pager', '--no-replace-objects', '-c', 'core.fsmonitor=false',
    '-c', 'core.untrackedCache=false', '-C', library, ...args], {
    encoding: 'utf8', timeout: 10000, maxBuffer: 1048576, stdio: ['ignore', 'pipe', 'pipe'],
    env: { ...process.env, GIT_CONFIG_NOSYSTEM: '1', GIT_CONFIG_GLOBAL: '/dev/null',
      GIT_OPTIONAL_LOCKS: '0', GIT_TERMINAL_PROMPT: '0' },
  });
}

function createImporter(library, imports = new Map()) {
  if (typeof library !== 'string' || !path.isAbsolute(library)) throw Error('Absolute library path required');
  noSymlinks(library);
  noSymlinks(path.join(library, 'src'));
  if (git(library, 'rev-parse', 'HEAD').trim() !== REVISION) throw Error('Pinned Omni revision required');
  if (git(library, 'status', '--porcelain=v1', '--untracked-files=all', '--ignored', '--', 'src').trim()) {
    throw Error('Clean pinned Omni src required, including ignored and untracked files');
  }
  return name => {
    if (typeof name !== 'string' || !/^@reactive\/src\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_-]+\.sol$/.test(name)) {
      throw Error('Unsupported import path');
    }
    const relative = name.slice('@reactive/'.length);
    const raw = readFile(path.join(library, relative));
    const pinned = git(library, 'show', `${REVISION}:${relative}`);
    if (!raw.equals(Buffer.from(pinned))) throw Error('Import differs from pinned Omni source');
    imports.set(name, { path: name, sha256: sha256(raw) });
    return { contents: raw.toString('utf8') };
  };
}

function outputPath(output) {
  if (typeof output !== 'string' || !path.isAbsolute(output)) throw Error('Absolute output path required');
  noSymlinks(path.dirname(output));
  if (!fs.statSync(path.dirname(output)).isDirectory()) throw Error('Existing output directory required');
  try {
    fs.lstatSync(output);
  } catch (error) {
    if (error.code === 'ENOENT') return output;
    throw error;
  }
  throw Error('Output must be a new file');
}

function canonical(value) {
  if (Array.isArray(value)) return value.map(canonical);
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
  }
  return value;
}

function compileArtifact({ library }) {
  const imports = new Map();
  const importer = createImporter(library, imports);
  const requireTools = createRequire(path.join(ROOT, 'integrations/reactive/package.json'));
  const solc = requireTools('solc');
  if (solc.version() !== COMPILER) throw Error('Pinned Solidity compiler required');
  const sourceHashes = [];
  const sources = Object.fromEntries(FILES.map(name => {
    const raw = readFile(path.join(ROOT, 'integrations/reactive/contracts', name));
    sourceHashes.push({ path: `integrations/reactive/contracts/${name}`, sha256: sha256(raw) });
    return [name, { content: raw.toString('utf8') }];
  }));
  const settings = {
    evmVersion: 'shanghai', optimizer: { enabled: false, runs: 200 },
    metadata: { bytecodeHash: 'ipfs', appendCBOR: true, useLiteralContent: false },
    outputSelection: { '*': { '': ['ast'], '*': ['abi', 'evm.bytecode.object', 'evm.bytecode.linkReferences',
      'evm.deployedBytecode.object', 'evm.deployedBytecode.immutableReferences', 'evm.deployedBytecode.linkReferences'] } },
  };
  const compiled = JSON.parse(solc.compile(JSON.stringify({ language: 'Solidity', sources, settings }), { import: importer }));
  if ((compiled.errors || []).some(error => error.severity === 'error')) throw Error('Solidity compilation failed');
  const identifiers = new Map();
  for (const [source, unit] of Object.entries(compiled.sources)) {
    const visit = (node, contract) => {
      if (!node || typeof node !== 'object') return;
      if (node.nodeType === 'ContractDefinition') contract = node.name;
      if (node.nodeType === 'VariableDeclaration' && node.mutability === 'immutable') {
        if (!contract || !Number.isSafeInteger(node.id) || identifiers.has(String(node.id))) {
          throw Error('Invalid immutable AST identity');
        }
        identifiers.set(String(node.id), {source, contract, name: node.name, type: node.typeDescriptions.typeString});
      }
      for (const value of Object.values(node)) {
        if (Array.isArray(value)) value.forEach(child => visit(child, contract));
        else if (value && typeof value === 'object') visit(value, contract);
      }
    };
    visit(unit.ast, null);
  }
  const contracts = FILES.map(file => {
    const name = path.basename(file, '.sol');
    const artifact = compiled.contracts[file][name];
    return {
      name, source: file, abi: artifact.abi,
      creation_bytecode: '0x' + artifact.evm.bytecode.object,
      creation_link_references: artifact.evm.bytecode.linkReferences,
      runtime_template: {
        bytecode: '0x' + artifact.evm.deployedBytecode.object,
        immutable_references: artifact.evm.deployedBytecode.immutableReferences,
        immutable_identifiers: Object.fromEntries(Object.keys(artifact.evm.deployedBytecode.immutableReferences).map(id => {
          if (!identifiers.has(id)) throw Error('Unknown immutable AST reference');
          return [id, identifiers.get(id)];
        })),
        link_references: artifact.evm.deployedBytecode.linkReferences,
        deployed_runtime_pin: false,
      },
    };
  });
  const record = {
    format_version: 1, artifact_kind: 'offline-compiler-output',
    compiler: { version: COMPILER,
      soljson_sha256: sha256(readFile(requireTools.resolve('solc/soljson.js'), 16777216)) },
    settings, settings_sha256: sha256(JSON.stringify(canonical(settings))), library_revision: REVISION,
    sources: sourceHashes, imports: [...imports.values()].sort((a, b) => a.path.localeCompare(b.path, 'en')),
    contracts,
    limitations: [
      'Runtime templates contain unpatched constructor immutables; they are not deployed runtime pins.',
      'Compilation does not establish deployment, constructor configuration, reviewed behavior or chain finality.',
      'No wallet, accounts, RPC, deployment, broadcast or inference is used.',
    ],
  };
  return canonical(record);
}

function build({ library, output }) {
  const target = outputPath(output);
  const record = compileArtifact({library});
  const bytes = JSON.stringify(record, null, 2) + '\n';
  // Use an operator-controlled local directory. Ancestor checks do not promise
  // isolation from another process concurrently replacing parent directories.
  noSymlinks(path.dirname(target));
  const fd = fs.openSync(target, fs.constants.O_WRONLY | fs.constants.O_CREAT | fs.constants.O_EXCL | fs.constants.O_NOFOLLOW, 0o600);
  try { fs.writeFileSync(fd, bytes); } finally { fs.closeSync(fd); }
  return record;
}

module.exports = { build, compileArtifact, createImporter };
if (require.main === module) {
  try {
    const args = process.argv.slice(2);
    if (args.length !== 4 || !['--library', '--output'].includes(args[0])
        || !['--library', '--output'].includes(args[2]) || args[0] === args[2]) {
      throw Error('Usage: node scripts/build_reactive.cjs --library ABSOLUTE_CHECKOUT --output NEW_ABSOLUTE_JSON');
    }
    build(Object.fromEntries([[args[0].slice(2), args[1]], [args[2].slice(2), args[3]]]));
    console.log('Offline Reactive compiler artifacts written; runtime templates are not deployed runtime pins.');
  } catch (error) {
    console.error(`Reactive build failed (${error.code || error.name}); no deployed evidence was produced.`);
    process.exitCode = 1;
  }
}
