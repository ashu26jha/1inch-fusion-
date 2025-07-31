import anyTest from 'ava';
import { KeyPair, Worker } from 'near-workspaces';
import { setDefaultResultOrder } from 'dns';
setDefaultResultOrder('ipv4first');

/** @typedef {import('near-workspaces').NearAccount} NearAccount */
/** @type {import('ava').TestFn<{worker: Worker, accounts: Record<string, NearAccount>}>} */
const test = anyTest;

// ---------------------------------------------------------------------------
// Life-cycle
// ---------------------------------------------------------------------------

test.beforeEach(async (t) => {
    const worker = (t.context.worker = await Worker.init());
    t.context.accounts = { root: worker.rootAccount };
});

test.afterEach.always(async (t) => {
    await t.context.worker.tearDown();
});

// ---------------------------------------------------------------------------
// Smoke tests – these need NO pre-compiled contracts or external RPC access.
// ---------------------------------------------------------------------------

test('creates a dev account', async (t) => {
    const { root } = t.context.accounts;
    const acc = await root.devCreateAccount();
    t.regex(acc.accountId, /^dev-\d+-\d+\.test\.near$/);
});

test('creates a named sub-account', async (t) => {
    const { root } = t.context.accounts;
    const sub = await root.createSubAccount('alice');
    t.is(sub.accountId, `alice.${root.accountId}`);
});

test('creates an account with a supplied key pair', async (t) => {
    const { root } = t.context.accounts;
    const keyPair = KeyPair.fromRandom('ED25519');
    const id = 'bob.test.near';
    const bob = await root.createAccount(id, {
        keyPair,
        // 1 NEAR in yoctoNEAR (10^24)
        initialBalance: '1000000000000000000000000',
    });
    t.is(bob.accountId, id);
});

test('reads an account balance', async (t) => {
    const { root } = t.context.accounts;
    const acc = await root.devCreateAccount();
    const { total } = await acc.balance();
    t.true(total > 0n);
}); 