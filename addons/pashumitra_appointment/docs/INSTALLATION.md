# Installation & Upgrade Instructions

```powershell
# Fresh install on separate test database (auto-installs pashumitra_core and calendar)
C:\odoo-dev\venv\Scripts\python.exe C:\odoo-dev\odoo\odoo-bin `
  --db_user=<DB_USER> --db_password=<DB_PASSWORD> --db_host=127.0.0.1 --db_port=4000 `
  --addons-path=C:\odoo-dev\odoo\addons,C:\odoo-dev\Oddo_Hackathon_JG_University\addons `
  -d pashumitra_apt_test -i pashumitra_appointment --stop-after-init --no-http

# Upgrade existing database
C:\odoo-dev\venv\Scripts\python.exe C:\odoo-dev\odoo\odoo-bin `
  --db_user=<DB_USER> --db_password=<DB_PASSWORD> --db_host=127.0.0.1 --db_port=4000 `
  --addons-path=C:\odoo-dev\odoo\addons,C:\odoo-dev\Oddo_Hackathon_JG_University\addons `
  -d pashumitra_apt_test -u pashumitra_appointment --stop-after-init --no-http
```

Default rooms (`CR-01`, `CR-02`, `GB-01`, `GB-02`), grooming services (`GRM-BATH`, `GRM-FULL`, `GRM-NAIL`, `GRM-DSHD`), reminder email template, and 15-minute cron are seeded automatically.
