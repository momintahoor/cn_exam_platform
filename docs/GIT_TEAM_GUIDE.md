# Team Git guide (5 members, no merge conflicts)

Each member has their own zip. The zips contain **different files only** (no file appears in two zips), so nobody overwrites anybody.

| Zip | Owner |
|---|---|
| Hizb Ullah.zip | Networking, skeleton, shared files, docs, scripts |
| Momin Tahoor.zip | Authentication |
| Taha Yasin.zip | Exam management |
| Taha Waseem.zip | Answer submission and exam pages |
| Safwan Ghani.zip | Result processing |

## Order
1. **Hizb first** (creates the repository content and `.gitignore`).
2. Everyone else after that, in any order.

## Steps for each member
```bash
git clone <repository-url>
cd <repository-folder>
# extract YOUR zip into this folder (Extract All -> choose the repository folder; keep folders as they are)
git status                      # should list only your files
git add .
git commit -m "Add <your module>"
git pull --rebase origin main
git push origin main
```
Never commit `.env`, `venv/`, `logs/*.log` (they are in `.gitignore`).
