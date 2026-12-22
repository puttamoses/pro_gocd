# Christmas Wishes

Python 3 web app. Test: `python3 -m unittest` | Run: `python3 app.py` (port 8000)

GoCD (ci.gocd.yaml): test -> build and push a Docker image. The agent needs git, python3 and Docker.
Set DOCKER_USERNAME in ci.gocd.yaml and run `sudo -u go docker login` on the agent.
The bike app is kept on the `moses-bikes` branch.
