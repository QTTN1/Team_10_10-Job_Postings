FROM apache/airflow:3.4.0
COPY jobguard_phase1_5/requirements.txt /req.txt
RUN pip install --no-cache-dir -r /req.txt