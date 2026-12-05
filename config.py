import os

DEFAULT_CONFIG = {
    "db_host": "localhost", "db_port": 3306, "db_user": "root", "db_password": "",
    "db_name": "library_db", "smtp_server": "smtp.gmail.com", "smtp_port": 587,
    "smtp_email": "example@gmail.com", "smtp_password": "", "fine_per_day": 5000,
    "api_base_url": "http://127.0.0.1:8080",
}

def load_config(env_file=".env"):
    cfg = DEFAULT_CONFIG.copy()
    env_vals = {}
    if os.path.exists(env_file):
        with open(env_file, encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, v = s.split("=", 1)
                    env_vals[k.strip().lower()] = v.strip().strip("'\"")
    for k in cfg:
        v = os.environ.get(k.upper(), env_vals.get(k))
        if v is not None:
            try: cfg[k] = int(v) if isinstance(cfg[k], int) else v
            except ValueError: cfg[k] = v
    return cfg
