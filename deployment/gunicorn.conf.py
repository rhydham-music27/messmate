import multiprocessing

bind = '0.0.0.0:8000'
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = 'sync'
timeout = 120
keepalive = 5
max_requests = 1000
max_requests_jitter = 50
accesslog = '-'  # stdout by default; override to file in prod
errorlog = '-'   # stderr by default; override to file in prod
loglevel = 'info'
daemon = False
