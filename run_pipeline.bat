@echo off
echo ========================================================
echo  Executing End-to-End Hadoop MapReduce Pipeline
echo ========================================================
echo 1. Preprocessing raw datasets...
python preprocessing/preprocess.py
echo 2. Running Hadoop MapReduce Jobs on Ubuntu VM...
python hadoop/hadoop_runner.py
echo 3. Populating database with newly detected anomalies...
python resolution_engine/database.py
echo ========================================================
echo  Pipeline Execution Complete!
echo ========================================================
pause