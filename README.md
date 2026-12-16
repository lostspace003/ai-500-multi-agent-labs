# AI-500 labs: design multi-agent AI solutions on Azure

The hands-on labs for the AI-500 video course. Watch a lesson, then build the same thing yourself in Python.

- **Videos:** [AI-500 playlist on YouTube](https://www.youtube.com/playlist?list=PLH4LI4vzbbrA)
- **Full course on Udemy:** [AI-500: designing and implementing multi-agent AI solutions](https://www.udemy.com/course/ai-500-designing-and-implementing-multi-agent-ai-solutions-r/)
- **Gennoor Learning Studio:** [gennoor.com/studio/ai-500](https://www.gennoor.com/studio/ai-500)

## Start here

1. Read [Before you start](Before%20you%20start.pdf): the accounts, tools and Azure resources the labs use.
2. Select **Code**, then **Download ZIP**, and unpack it. Where a guide says `labs/module-01`, it means the folder `module-1` here.
3. Follow the lab guide in `module-1`.

## The labs

Everything happens at Larkspur Mutual, an invented insurance company.

| Lab | You build | Lab guide | Demo guide |
|---|---|---|---|
| [1](module-1) | A durable claims agent: a bounded loop, function tools, plan and critique, checkpoints, forks, and a move from Agents v1 to v2 | [PDF](module-1/Module%201%20-%20Lab%20guide.pdf) | [PDF](module-1/Module%201%20-%20Demo%20guide.pdf) |

The next lab is added when its videos are published.

## Good to know

- Copy `.env.example` to `.env` and put your own values there. `.env` is never uploaded: `.gitignore` keeps it out.
- Use the model names in `.env.example`. They are the ones lab 1 was built with.
- The code signs in with `az login`, so it needs no keys.
- Azure resources cost money while they exist. The guides end with the clean-up steps.
- All names, claims and policies are invented.

© Gennoor Tech. Use these files for your own learning. Please do not resell or republish them.
