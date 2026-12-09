# InstaDB

A second-year DBIS course project that models an Instagram-style social network in MySQL 8.0. The focus is the relational database. A local Flask and React app lets you explore the data and demonstrate database behavior. Antigravity was used to build the application around the SQL project.

## Explore the database

Start with the [ER diagram](ER%20Diagram%20of%20the%20project.png) and the [SQL project guide](PROJECT_GUIDE.md). The 20 tables cover accounts, follows, posts, comments, stories, messaging and notifications.

| File | What to look for |
| --- | --- |
| [Schema](01_schema.sql) | A composite foreign key keeps a comment reply on the same post as its parent. |
| [Triggers](02_triggers.sql) | Rules for private accounts and close-friends stories, plus counters updated when users interact. |
| [Sample data](03_sample_data.sql) | Seed records for exploring the social graph. |
| [Queries and database objects](04_queries_and_objects.sql) | Views, stored routines, recursive comment threads and two-hop follow recommendations. |
| [Transactions](05_transactions.sql) | Commit, rollback, savepoints and examples for two MySQL sessions. |
| [Negative tests](06_negative_tests.sql) | A 32-case suite that attempts invalid operations and reports which ones the database rejects. |

## Run the SQL

Use a disposable MySQL 8.0 instance. **The first script drops and recreates the entire `insta_db` database.** Start the MySQL client from the project directory with an account that can create databases and stored routines.

```sh
mysql -u root -p
```

At the MySQL prompt, run the six numbered scripts in order with the included runner.

```sql
SOURCE 00_run_all.sql;
```

The final result set shows the negative-test totals. The two-session exercises in the transactions script include instructions for running them manually.

## Run the local app

From the project directory on Windows, run the following in PowerShell.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open <http://127.0.0.1:5000>. The app can show in-memory sample data when MySQL is unavailable. Some routes also fall back to sample data after a query error. The feed API reports its data source as `mysql` or `mock`.

To connect the demo to your disposable database, copy `.env.example` to `.env`, enter the connection details, and restart Flask. Keep `.env` local. The app includes a demo account switcher and database setup controls intended for local use.

## Course materials

- [Project report](CS207_InstaDB_Comprehensive_Project_Report.pdf)
- [Presentation](CS207_InstaDB_Judges_Presentation.pptx)
- [Guide to triggers, transactions and Python](CS207_InstaDB_Triggers_Transactions_Python_Guide.pdf)
