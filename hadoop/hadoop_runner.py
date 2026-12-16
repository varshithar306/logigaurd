import os
import sys
import subprocess
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import config

def run_ssh_command(cmd, timeout=300):
    ssh_cmd = [
        "ssh",
        "-i", config.VM_SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        "-o", "BatchMode=yes",
        "-p", str(config.VM_PORT),
        f"{config.VM_USER}@{config.VM_HOST}",
        cmd
    ]
    print(f"[Hadoop Runner] Executing remote command:\n  {cmd}")
    start_time = time.time()
    res = subprocess.run(ssh_cmd, capture_output=True, text=True, timeout=timeout)
    elapsed = time.time() - start_time
    
    if res.returncode != 0:
        print(f"[Hadoop Runner] Command output (code {res.returncode}):\n{res.stderr}\n{res.stdout}")
    else:
        print(f"[Hadoop Runner] Success in {elapsed:.2f}s")
        
    return {
        "returncode": res.returncode,
        "stdout": res.stdout,
        "stderr": res.stderr,
        "elapsed": elapsed
    }

def setup_hdfs_directories():
    cmd = (
        f"ln -sfn '/mnt/bdtdataset/processed data' /home/{config.VM_USER}/processed_data && "
        f"{config.HADOOP_HOME}/bin/hdfs dfs -mkdir -p {config.HDFS_INPUT_DIR} && "
        f"{config.HADOOP_HOME}/bin/hdfs dfs -mkdir -p {config.HDFS_OUTPUT_DIR} && "
        f"{config.HADOOP_HOME}/bin/hdfs dfs -ls /bdtdataset"
    )
    return run_ssh_command(cmd)

def upload_data_to_hdfs():
    cmd = (
        f"{config.HADOOP_HOME}/bin/hdfs dfs -put -f /home/{config.VM_USER}/processed_data/route_clean.tsv {config.HDFS_INPUT_DIR}/ && "
        f"{config.HADOOP_HOME}/bin/hdfs dfs -put -f /home/{config.VM_USER}/processed_data/maintenance_clean.tsv {config.HDFS_INPUT_DIR}/ && "
        f"{config.HADOOP_HOME}/bin/hdfs dfs -put -f /home/{config.VM_USER}/processed_data/gps_clean.tsv {config.HDFS_INPUT_DIR}/ && "
        f"{config.HADOOP_HOME}/bin/hdfs dfs -ls -h {config.HDFS_INPUT_DIR}"
    )
    return run_ssh_command(cmd, timeout=300)

def run_route_job():
    print("\n" + "="*60)
    print("SUBMITTING HADOOP MAPREDUCE JOB 1: ROUTE & DELIVERY DELAYS")
    print("="*60)
    clean_cmd = f"{config.HADOOP_HOME}/bin/hdfs dfs -rm -r -f {config.HDFS_ROUTE_OUT}"
    run_ssh_command(clean_cmd)
    
    job_cmd = (
        f"{config.HADOOP_HOME}/bin/hadoop jar {config.HADOOP_STREAMING_JAR} "
        f"-input {config.HDFS_INPUT_DIR}/route_clean.tsv "
        f"-output {config.HDFS_ROUTE_OUT} "
        f"-file /mnt/bdtdataset/mapreduce/route/mapper.py "
        f"-file /mnt/bdtdataset/mapreduce/route/reducer.py "
        f"-mapper 'python3 mapper.py' "
        f"-reducer 'python3 reducer.py'"
    )
    result = run_ssh_command(job_cmd, timeout=600)
    
    save_cmd = f"{config.HADOOP_HOME}/bin/hdfs dfs -cat {config.HDFS_ROUTE_OUT}/part-* > /home/{config.VM_USER}/processed_data/route_anomalies.tsv"
    run_ssh_command(save_cmd)
    return result

def run_maintenance_job():
    print("\n" + "="*60)
    print("SUBMITTING HADOOP MAPREDUCE JOB 2: VEHICLE MAINTENANCE")
    print("="*60)
    clean_cmd = f"{config.HADOOP_HOME}/bin/hdfs dfs -rm -r -f {config.HDFS_MAINT_OUT}"
    run_ssh_command(clean_cmd)
    
    job_cmd = (
        f"{config.HADOOP_HOME}/bin/hadoop jar {config.HADOOP_STREAMING_JAR} "
        f"-input {config.HDFS_INPUT_DIR}/maintenance_clean.tsv "
        f"-output {config.HDFS_MAINT_OUT} "
        f"-file /mnt/bdtdataset/mapreduce/maintenance/mapper.py "
        f"-file /mnt/bdtdataset/mapreduce/maintenance/reducer.py "
        f"-mapper 'python3 mapper.py' "
        f"-reducer 'python3 reducer.py'"
    )
    result = run_ssh_command(job_cmd, timeout=300)
    
    save_cmd = f"{config.HADOOP_HOME}/bin/hdfs dfs -cat {config.HDFS_MAINT_OUT}/part-* > /home/{config.VM_USER}/processed_data/maint_anomalies.tsv"
    run_ssh_command(save_cmd)
    return result

def run_telemetry_job():
    print("\n" + "="*60)
    print("SUBMITTING HADOOP MAPREDUCE JOB 3: GPS SPEED, FUEL & STOPPAGE")
    print("="*60)
    clean_cmd = f"{config.HADOOP_HOME}/bin/hdfs dfs -rm -r -f {config.HDFS_GPS_OUT}"
    run_ssh_command(clean_cmd)
    
    job_cmd = (
        f"{config.HADOOP_HOME}/bin/hadoop jar {config.HADOOP_STREAMING_JAR} "
        f"-input {config.HDFS_INPUT_DIR}/gps_clean.tsv "
        f"-output {config.HDFS_GPS_OUT} "
        f"-file /mnt/bdtdataset/mapreduce/telemetry/mapper.py "
        f"-file /mnt/bdtdataset/mapreduce/telemetry/reducer.py "
        f"-mapper 'python3 mapper.py' "
        f"-reducer 'python3 reducer.py'"
    )
    result = run_ssh_command(job_cmd, timeout=600)
    
    save_cmd = f"{config.HADOOP_HOME}/bin/hdfs dfs -cat {config.HDFS_GPS_OUT}/part-* > /home/{config.VM_USER}/processed_data/gps_anomalies.tsv"
    run_ssh_command(save_cmd)
    return result

def run_all_hadoop_jobs():
    print("[Hadoop Runner] Starting end-to-end Hadoop MapReduce pipeline execution...")
    setup_hdfs_directories()
    upload_data_to_hdfs()
    
    res1 = run_route_job()
    res2 = run_maintenance_job()
    res3 = run_telemetry_job()
    
    print("\n" + "="*60)
    print("[Hadoop Runner] ALL 3 MAPREDUCE JOBS FINISHED EXECUTION!")
    print("="*60)
    return {"route": res1, "maintenance": res2, "telemetry": res3}

if __name__ == "__main__":
    run_all_hadoop_jobs()