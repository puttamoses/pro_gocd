# GoCD demo

Stages: test -> build -> deploy (manual). Agents need Linux, git, python3 and tar.

1. Push this folder to a Git repo (branch `main`) and set its URL in `demo.gocd.yaml`.
2. In GoCD: Admin > Config Repositories > Add. Choose the YAML plugin, enter the repo URL,
   and allow the rule for pipeline group `testing` (type Pipeline Group, resource `testing`).
3. Enable an agent on the Agents page.
4. Open the dashboard, unpause `gocd-demo` if paused, and trigger it.
5. After build passes, run the deploy stage manually.

Try this: change the expected value in `test_app.py` to 6, push, and watch the test stage fail.
