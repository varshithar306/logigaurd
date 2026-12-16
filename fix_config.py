import xml.etree.ElementTree as ET

mapred_xml = """<?xml version="1.0"?>
<configuration>
<property>
  <name>mapreduce.framework.name</name>
  <value>yarn</value>
</property>
<property>
  <name>yarn.app.mapreduce.am.env</name>
  <value>HADOOP_MAPRED_HOME=/home/varshithar306/hadoop-3.4.3</value>
</property>
<property>
  <name>mapreduce.map.env</name>
  <value>HADOOP_MAPRED_HOME=/home/varshithar306/hadoop-3.4.3</value>
</property>
<property>
  <name>mapreduce.reduce.env</name>
  <value>HADOOP_MAPRED_HOME=/home/varshithar306/hadoop-3.4.3</value>
</property>
<property>
  <name>mapreduce.application.classpath</name>
  <value>/home/varshithar306/hadoop-3.4.3/etc/hadoop:/home/varshithar306/hadoop-3.4.3/share/hadoop/common/lib/*:/home/varshithar306/hadoop-3.4.3/share/hadoop/common/*:/home/varshithar306/hadoop-3.4.3/share/hadoop/hdfs:/home/varshithar306/hadoop-3.4.3/share/hadoop/hdfs/lib/*:/home/varshithar306/hadoop-3.4.3/share/hadoop/hdfs/*:/home/varshithar306/hadoop-3.4.3/share/hadoop/mapreduce/*:/home/varshithar306/hadoop-3.4.3/share/hadoop/yarn:/home/varshithar306/hadoop-3.4.3/share/hadoop/yarn/lib/*:/home/varshithar306/hadoop-3.4.3/share/hadoop/yarn/*</value>
</property>
</configuration>
"""

yarn_xml = """<?xml version="1.0"?>
<configuration>
<property>
  <name>yarn.nodemanager.aux-services</name>
  <value>mapreduce_shuffle</value>
</property>
<property>
  <name>yarn.nodemanager.aux-services.mapreduce.shuffle.class</name>
  <value>org.apache.hadoop.mapred.ShuffleHandler</value>
</property>
<property>
  <name>yarn.application.classpath</name>
  <value>/home/varshithar306/hadoop-3.4.3/etc/hadoop,/home/varshithar306/hadoop-3.4.3/share/hadoop/common/lib/*,/home/varshithar306/hadoop-3.4.3/share/hadoop/common/*,/home/varshithar306/hadoop-3.4.3/share/hadoop/hdfs,/home/varshithar306/hadoop-3.4.3/share/hadoop/hdfs/lib/*,/home/varshithar306/hadoop-3.4.3/share/hadoop/hdfs/*,/home/varshithar306/hadoop-3.4.3/share/hadoop/mapreduce/*,/home/varshithar306/hadoop-3.4.3/share/hadoop/yarn,/home/varshithar306/hadoop-3.4.3/share/hadoop/yarn/lib/*,/home/varshithar306/hadoop-3.4.3/share/hadoop/yarn/*</value>
</property>
</configuration>
"""

# Verify XML syntax
ET.fromstring(mapred_xml)
ET.fromstring(yarn_xml)

with open('/home/varshithar306/hadoop-3.4.3/etc/hadoop/mapred-site.xml', 'w') as f:
    f.write(mapred_xml.strip() + "\n")

with open('/home/varshithar306/hadoop-3.4.3/etc/hadoop/yarn-site.xml', 'w') as f:
    f.write(yarn_xml.strip() + "\n")

print("SUCCESS: mapred-site.xml and yarn-site.xml cleanly configured and validated!")