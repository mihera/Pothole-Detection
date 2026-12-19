# Git: commit regularly AS YOU REALLY WORK (they check history)
One-time setup (Windows, Git installed):
```bat
cd pothole-crack-detection
git init -b main
git config user.name "Your Name"
git config user.email "you@example.com"
```
Create an empty PUBLIC repo on github.com (no README), then:
```bat
git remote add origin https://github.com/<you>/pothole-crack-detection.git
```
Commit after each real step (push each time: `git push -u origin main` first time, then `git push`):
1. `git add .gitignore README.md requirements.txt && git commit -m "Project skeleton, README draft, requirements"`
2. `git add backend tests && git commit -m "Backend: severity, duplicate filter, database, schemas + tests"` (after `python tests\test_logic.py` passes)
3. `git add backend/main.py backend/model.py backend/detection.py && git commit -m "FastAPI endpoints /predict /report /reports /ws"`
4. `git add frontend && git commit -m "Dashboard, live camera and upload pages"`
5. `git add training && git commit -m "Colab training notebook"`
6. After training: `git add models results docs/training_report.md && git commit -m "Trained weights and training report (test mAP per class)"`
7. After local test: fix bugs, commit each fix separately with a clear message.
8. `git add Dockerfile docs/DEPLOYMENT.md && git commit -m "Docker + deployment guide"`, then after deploying: `git commit -am "Add live URL and FPS"`
9. After road test: `git add docs/ROAD_TEST.md README.md && git commit -m "Real road test results"`; add video/link in a final commit.
Do the commits at the times you actually finish each step, not all in a row.
