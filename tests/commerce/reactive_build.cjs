// Genuine pinned-library compilation; no wallet, RPC or local EVM is created.
const assert = require('node:assert/strict');
const { test, after } = require('node:test');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync, spawnSync } = require('node:child_process');

const root = path.resolve(__dirname, '../..');
const library = process.env.REACTIVE_LIB;
if (!library) throw Error('Set REACTIVE_LIB to the pinned Omni library checkout');
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'dealpilot-reactive-build-test-'));
after(() => fs.rmSync(temporary, { recursive: true, force: true }));
const builder = () => require('../../scripts/build_reactive.cjs');
const output = name => path.join(temporary, name);
const run = (...args) => spawnSync(process.execPath, [path.join(root, 'scripts/build_reactive.cjs'), ...args],
  { cwd: temporary, encoding: 'utf8', timeout: 30000 });
function clone(name) {
  const target = output(name);
  execFileSync('git', ['-c', 'init.defaultBranch=main', 'clone', '--quiet', '--no-hardlinks', '--', library, target]);
  return target;
}

test('CLI builds reproducible genuine artifacts with explicit runtime template limits', () => {
  const first = output('first.json'), second = output('second.json');
  for (const target of [first, second]) {
    const result = run('--library', library, '--output', target);
    assert.equal(result.status, 0, result.stderr);
  }
  assert.deepEqual(fs.readFileSync(first), fs.readFileSync(second));
  const record = JSON.parse(fs.readFileSync(first));
  assert.equal(record.library_revision, '3ade0dcf1d27e67e5783ef807e73a1b9e0c0cce8');
  assert.equal(record.compiler.version, '0.8.39+commit.ce47f2c8.Emscripten.clang');
  assert.match(record.compiler.soljson_sha256, /^[0-9a-f]{64}$/);
  assert.match(record.settings_sha256, /^[0-9a-f]{64}$/);
  assert.equal(record.settings.evmVersion, 'shanghai');
  assert.equal(record.contracts.length, 3);
  assert.ok(record.sources.every(source => /^[0-9a-f]{64}$/.test(source.sha256)));
  assert.ok(record.imports.some(source => source.path === '@reactive/src/base/AbstractReactive.sol'));
  for (const contract of record.contracts) {
    assert.ok(contract.abi.length);
    assert.match(contract.creation_bytecode, /^0x[0-9a-f]+$/);
    assert.match(contract.runtime_template.bytecode, /^0x[0-9a-f]+$/);
    assert.equal(contract.runtime_template.deployed_runtime_pin, false);
    assert.ok(contract.runtime_template.immutable_references);
  }
  assert.ok(Object.keys(record.contracts.find(c => c.name === 'PriceGuardReactive').runtime_template.immutable_references).length);
  assert.ok(record.limitations.some(text => text.includes('immutables')));
  assert.equal(fs.statSync(first).mode & 0o777, 0o600);
  assert.ok(!fs.readFileSync(first, 'utf8').includes(temporary));
});

test('existing output, leaf symlink and symlink parent are rejected without alteration', () => {
  const build = builder().build;
  const existing = output('existing.json');
  fs.writeFileSync(existing, 'preserved');
  const symlink = output('leaf.json');
  fs.symlinkSync(existing, symlink);
  const realParent = output('real-parent');
  fs.mkdirSync(realParent);
  const linkedParent = output('linked-parent');
  fs.symlinkSync(realParent, linkedParent);
  for (const target of [existing, symlink, path.join(linkedParent, 'new.json')]) {
    assert.throws(() => build({ library, output: target }));
  }
  assert.equal(fs.readFileSync(existing, 'utf8'), 'preserved');
  assert.deepEqual(fs.readdirSync(realParent), []);
});

test('wrong revision, dirty tracked sources and ignored/untracked sources fail before output', () => {
  const build = builder().build;
  const wrong = clone('wrong-revision');
  execFileSync('git', ['-C', wrong, '-c', 'user.name=Build Test', '-c', 'user.email=build@example.invalid',
    '-c', 'commit.gpgsign=false', 'commit', '--quiet', '--allow-empty', '-m', 'wrong revision']);
  const dirty = clone('dirty');
  fs.appendFileSync(path.join(dirty, 'src/base/AbstractReactive.sol'), '\n// dirty\n');
  const ignored = clone('ignored');
  fs.appendFileSync(path.join(ignored, '.git/info/exclude'), '\nsrc/ignored.sol\n');
  fs.writeFileSync(path.join(ignored, 'src/ignored.sol'), 'pragma solidity ^0.8.29;');
  const untracked = clone('untracked');
  fs.writeFileSync(path.join(untracked, 'src/untracked.sol'), 'pragma solidity ^0.8.29;');
  for (const [index, checkout] of [wrong, dirty, ignored, untracked].entries()) {
    const target = output(`rejected-${index}.json`);
    assert.throws(() => build({ library: checkout, output: target }));
    assert.equal(fs.existsSync(target), false);
  }
});

test('import callback confines names and rejects changed or symlinked pinned files', () => {
  const load = builder().createImporter(library);
  for (const name of ['../../secret', '/etc/passwd', '@reactive/src/../README.md',
    '@reactive/src/base/../../README.md', '@reactive/src\\base\\AbstractReactive.sol',
    'https://example.invalid/import.sol', '@reactive/src/missing.sol']) {
    assert.throws(() => load(name));
  }
  assert.match(load('@reactive/src/base/AbstractReactive.sol').contents, /abstract contract AbstractReactive/);
  const changed = clone('changed-after-check');
  const checked = builder().createImporter(changed);
  fs.appendFileSync(path.join(changed, 'src/base/AbstractReactive.sol'), '// changed');
  assert.throws(() => checked('@reactive/src/base/AbstractReactive.sol'));
  const linked = clone('linked-import');
  const guarded = builder().createImporter(linked);
  const imported = path.join(linked, 'src/base/AbstractReactive.sol');
  fs.unlinkSync(imported);
  fs.symlinkSync(path.join(library, 'src/base/AbstractReactive.sol'), imported);
  assert.throws(() => guarded('@reactive/src/base/AbstractReactive.sol'));
  const alias = output('library-symlink');
  fs.symlinkSync(library, alias);
  assert.throws(() => builder().createImporter(alias));
});

test('CLI rejects unknown options and omits partial output after failure', () => {
  const target = output('bad-option.json');
  const result = run('--library', library, '--output', target, '--broadcast');
  assert.notEqual(result.status, 0);
  assert.equal(fs.existsSync(target), false);
});

test('library-configured fsmonitor helpers never execute', () => {
  const checkout = clone('configured-helper');
  const marker = output('helper-ran');
  const helper = path.join(checkout, 'helper.sh');
  fs.writeFileSync(helper, `#!/bin/sh\ntouch '${marker}'\n`, { mode: 0o700 });
  execFileSync('git', ['-C', checkout, 'config', 'core.fsmonitor', helper]);
  builder().createImporter(checkout)('@reactive/src/base/AbstractReactive.sol');
  assert.equal(fs.existsSync(marker), false);
});
