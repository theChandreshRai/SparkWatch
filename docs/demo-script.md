# SparkWatch local demo walkthrough

All simulator data is fictional. Use a local admin account; never put its password in a command or committed file.

## Start the app

1. Start PostgreSQL. In PowerShell at the repository root, run `cd backend`, then `.\.venv\Scripts\python.exe -m alembic upgrade head`, then `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`. Leave this terminal open.
2. In another PowerShell terminal at the repository root, run `cd frontend`, then `npm.cmd run dev`. Open the Vite URL, usually `http://localhost:5173`.
3. Sign in as your local admin.

## Import 36 meters and readings

In a third PowerShell terminal at the repository root:

```powershell
cd backend
.\.venv\Scripts\python.exe ..\simulator\send_readings.py --email admin@example.local
```

Replace the email with your admin email. The script prompts for the password without displaying it. It creates or reuses the 36 demo meters and uploads 25,920 readings in batches. Earlier timestamps already in your database are reported as rejected duplicates; new timestamps should still import. This may take several minutes. Regenerate the CSVs first if you want the 30 days to end near the current time.

## Show the result

1. Refresh **Dashboard**. **Meters Reporting** shows meters that sent a reading within the last two hours; **Buildings** shows each meter's last reading and stale status. Choose **Monthly** on the usage graph. The daily heatmap below it should have filled tiles for the imported days. Switch between Electricity and Water; both the graph and heatmap should change.
2. Open **Alerts**. Show the high-usage alert for the 15 kWh spike on `M005` and the possible-water-leak alert from ten consecutive 25-litre readings on `M022`.
3. Open **Readings** and find recent simulator readings. In `/docs`, authorize and run `GET /api/v1/dashboard/summary` to show the stored totals and real alert count.
4. Open **Insights & Reports**. Click **Generate recommendations** and show the period totals, reading counts, AI or rule-based source label, and suggested actions. Select a demo meter and request a forecast. Create an electricity target for one building covering the dates in the imported CSV. The target card shows actual usage, the limit, and percentage used. The bill estimate requires rates you enter; its result is illustrative.

If the daily card is zero, check the reading timestamps: it only sums readings since 00:00 IST today. Older imported days still appear in the monthly graph and heatmap.
