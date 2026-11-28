# Terminal 3 boundary

`policy.py` is local commercial policy; it never calls Terminal3. The optional
`sdk_boundary.mjs` uses the actual official stateless SDK for bounded identity,
read-only descriptor and delegation inspection. It cannot invoke a contract,
grant privileges, fund credits or authorize payments. It is inactive hosted.

See [setup, tests, credentials and remaining gates](../../docs/hackathon-mania/TERMINAL3_SDK_READS.md).
No real SDK identity/protected workflow/adoption evidence is claimed by the
synthetic tests. Do not install the full SDK alongside a different client version;
this profile deliberately uses only the documented standalone stateless component.
