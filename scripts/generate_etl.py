import os

ETL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "etl")

def get_connection_xml():
    return """
  <connection>
    <name>DW_InfraCore</name>
    <server>localhost</server>
    <type>MSSQLNATIVE</type>
    <access>Native</access>
    <database>DW_InfraCore</database>
    <port>35433</port>
    <username>dw_infracore_usr</username>
    <password>DWInfraCore2026</password>
    <servername/>
    <data_tablespace/>
    <index_tablespace/>
    <attributes>
      <attribute><code>EXTRA_OPTION_MSSQLNATIVE.trustServerCertificate</code><attribute>true</attribute></attribute>
      <attribute><code>FORCE_IDENTIFIERS_TO_LOWERCASE</code><attribute>N</attribute></attribute>
      <attribute><code>FORCE_IDENTIFIERS_TO_UPPERCASE</code><attribute>N</attribute></attribute>
      <attribute><code>IS_CLUSTERED</code><attribute>N</attribute></attribute>
      <attribute><code>MSSQLUseIntegratedSecurity</code><attribute>false</attribute></attribute>
      <attribute><code>MSSQL_DOUBLE_DECIMAL_SEPARATOR</code><attribute>N</attribute></attribute>
      <attribute><code>PORT_NUMBER</code><attribute>35433</attribute></attribute>
      <attribute><code>PRESERVE_RESERVED_WORD_CASE</code><attribute>Y</attribute></attribute>
      <attribute><code>QUOTE_ALL_FIELDS</code><attribute>N</attribute></attribute>
      <attribute><code>SUPPORTS_BOOLEAN_DATA_TYPE</code><attribute>Y</attribute></attribute>
      <attribute><code>SUPPORTS_TIMESTAMP_DATA_TYPE</code><attribute>Y</attribute></attribute>
      <attribute><code>USE_POOLING</code><attribute>N</attribute></attribute>
    </attributes>
  </connection>
"""

def generate_job():
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<job>
  <name>Job_DW_InfraCore</name>
  <description/>
  <extended_description/>
  <job_version/>
  <directory>/</directory>
  <created_user>-</created_user>
  <created_date>2026/04/12 12:00:00.000</created_date>
  <modified_user>-</modified_user>
  <modified_date>2026/04/12 12:00:00.000</modified_date>
  {get_connection_xml()}
  <slaveservers/>
  <job-log-table><connection/><schema/><table/><size_limit_lines/><interval/><timeout_days/></job-log-table>
  <jobentry-log-table><connection/><schema/><table/><timeout_days/></jobentry-log-table>
  <channel-log-table><connection/><schema/><table/><timeout_days/></channel-log-table>
  <pass_batchid>N</pass_batchid>
  <shared_objects_file/>
  <entries>
    <entry>
      <name>Start</name>
      <description/>
      <type>SPECIAL</type>
      <attributes/>
      <start>Y</start>
      <dummy>N</dummy>
      <repeat>N</repeat>
      <schedulerType>0</schedulerType>
      <intervalSeconds>0</intervalSeconds>
      <intervalMinutes>60</intervalMinutes>
      <hour>12</hour>
      <minutes>0</minutes>
      <weekDay>1</weekDay>
      <DayOfMonth>1</DayOfMonth>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>144</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
    <entry>
      <name>SQL-Eliminar Datos</name>
      <description/>
      <type>SQL</type>
      <attributes/>
      <sql>DELETE FROM fact.FACT_ANALYTICS_CURRENT;
DELETE FROM fact.FACT_ANALYTICS_HISTORY;
DELETE FROM dim.DIM_METRIC;
DELETE FROM dim.DIM_SOURCE;
DELETE FROM dim.DIM_VENDOR;
DELETE FROM dim.DIM_REGION;
DELETE FROM dim.DIM_CLIENT;
DELETE FROM dim.DIM_PRODUCT;
DELETE FROM dim.DIM_TIME;
DELETE FROM stg.UNIFIED_OS_ANALYTICS;

DBCC CHECKIDENT ('stg.UNIFIED_OS_ANALYTICS', RESEED, 0);
DBCC CHECKIDENT ('dim.DIM_TIME', RESEED, 0);
DBCC CHECKIDENT ('dim.DIM_PRODUCT', RESEED, 0);
DBCC CHECKIDENT ('dim.DIM_CLIENT', RESEED, 0);
DBCC CHECKIDENT ('dim.DIM_REGION', RESEED, 0);
DBCC CHECKIDENT ('dim.DIM_VENDOR', RESEED, 0);
DBCC CHECKIDENT ('dim.DIM_SOURCE', RESEED, 0);
DBCC CHECKIDENT ('dim.DIM_METRIC', RESEED, 0);
DBCC CHECKIDENT ('fact.FACT_ANALYTICS_HISTORY', RESEED, 0);
DBCC CHECKIDENT ('fact.FACT_ANALYTICS_CURRENT', RESEED, 0);</sql>
      <useVariableSubstitution>F</useVariableSubstitution>
      <sqlfromfile>F</sqlfromfile>
      <sqlfilename/>
      <sendOneStatement>F</sendOneStatement>
      <connection>DW_InfraCore</connection>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>288</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
    <entry>
      <name>Transformacion 1</name>
      <description/>
      <type>TRANS</type>
      <attributes/>
      <specification_method>filename</specification_method>
      <trans_object_id/>
      <filename>${{Internal.Job.Filename.Directory}}/Transform1.ktr</filename>
      <transname/>
      <arg_from_previous>N</arg_from_previous>
      <params_from_previous>N</params_from_previous>
      <exec_per_row>N</exec_per_row>
      <clear_rows>N</clear_rows>
      <clear_files>N</clear_files>
      <set_logfile>N</set_logfile>
      <logfile/>
      <logext/>
      <add_date>N</add_date>
      <add_time>N</add_time>
      <loglevel>Basic</loglevel>
      <cluster>N</cluster>
      <slave_server_name/>
      <set_append_logfile>N</set_append_logfile>
      <wait_until_finished>Y</wait_until_finished>
      <follow_abort_remote>N</follow_abort_remote>
      <create_parent_folder>N</create_parent_folder>
      <logging_remote_work>N</logging_remote_work>
      <run_configuration>Pentaho local</run_configuration>
      <suppress_result_data>N</suppress_result_data>
      <parameters>
        <pass_all_parameters>Y</pass_all_parameters>
      </parameters>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>432</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
    <entry>
      <name>Transformacion 2</name>
      <description/>
      <type>TRANS</type>
      <attributes/>
      <specification_method>filename</specification_method>
      <trans_object_id/>
      <filename>${{Internal.Job.Filename.Directory}}/Transform2.ktr</filename>
      <transname/>
      <arg_from_previous>N</arg_from_previous>
      <params_from_previous>N</params_from_previous>
      <exec_per_row>N</exec_per_row>
      <clear_rows>N</clear_rows>
      <clear_files>N</clear_files>
      <set_logfile>N</set_logfile>
      <logfile/>
      <logext/>
      <add_date>N</add_date>
      <add_time>N</add_time>
      <loglevel>Basic</loglevel>
      <cluster>N</cluster>
      <slave_server_name/>
      <set_append_logfile>N</set_append_logfile>
      <wait_until_finished>Y</wait_until_finished>
      <follow_abort_remote>N</follow_abort_remote>
      <create_parent_folder>N</create_parent_folder>
      <logging_remote_work>N</logging_remote_work>
      <run_configuration>Pentaho local</run_configuration>
      <suppress_result_data>N</suppress_result_data>
      <parameters>
        <pass_all_parameters>Y</pass_all_parameters>
      </parameters>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>544</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
    <entry>
      <name>Transformacion 3</name>
      <description/>
      <type>TRANS</type>
      <attributes/>
      <specification_method>filename</specification_method>
      <trans_object_id/>
      <filename>${{Internal.Job.Filename.Directory}}/Transform3.ktr</filename>
      <transname/>
      <arg_from_previous>N</arg_from_previous>
      <params_from_previous>N</params_from_previous>
      <exec_per_row>N</exec_per_row>
      <clear_rows>N</clear_rows>
      <clear_files>N</clear_files>
      <set_logfile>N</set_logfile>
      <logfile/>
      <logext/>
      <add_date>N</add_date>
      <add_time>N</add_time>
      <loglevel>Basic</loglevel>
      <cluster>N</cluster>
      <slave_server_name/>
      <set_append_logfile>N</set_append_logfile>
      <wait_until_finished>Y</wait_until_finished>
      <follow_abort_remote>N</follow_abort_remote>
      <create_parent_folder>N</create_parent_folder>
      <logging_remote_work>N</logging_remote_work>
      <run_configuration>Pentaho local</run_configuration>
      <suppress_result_data>N</suppress_result_data>
      <parameters>
        <pass_all_parameters>Y</pass_all_parameters>
      </parameters>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>656</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
    <entry>
      <name>Success</name>
      <description/>
      <type>SUCCESS</type>
      <attributes/>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>784</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
  </entries>
  <hops>
    <hop>
      <from>Start</from><to>SQL-Eliminar Datos</to><from_nr>0</from_nr><to_nr>0</to_nr><enabled>Y</enabled><evaluation>Y</evaluation><unconditional>Y</unconditional>
    </hop>
    <hop>
      <from>SQL-Eliminar Datos</from><to>Transformacion 1</to><from_nr>0</from_nr><to_nr>0</to_nr><enabled>Y</enabled><evaluation>Y</evaluation><unconditional>N</unconditional>
    </hop>
    <hop>
      <from>Transformacion 1</from><to>Transformacion 2</to><from_nr>0</from_nr><to_nr>0</to_nr><enabled>Y</enabled><evaluation>Y</evaluation><unconditional>N</unconditional>
    </hop>
    <hop>
      <from>Transformacion 2</from><to>Transformacion 3</to><from_nr>0</from_nr><to_nr>0</to_nr><enabled>Y</enabled><evaluation>Y</evaluation><unconditional>N</unconditional>
    </hop>
    <hop>
      <from>Transformacion 3</from><to>Success</to><from_nr>0</from_nr><to_nr>0</to_nr><enabled>Y</enabled><evaluation>Y</evaluation><unconditional>N</unconditional>
    </hop>
  </hops>
  <notepads/>
  <attributes/>
</job>
"""
    with open(os.path.join(ETL_DIR, "Job.kjb"), "w", encoding="utf-8") as f:
        f.write(xml)

def generate_transform1():
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<transformation>
  <info>
    <name>Transformacion 1 Estructura Staging</name>
    <description/>
    <extended_description/>
    <trans_version/>
    <trans_type>Normal</trans_type>
    <directory>/</directory>
    <parameters/>
    <log><trans-log-table><connection/><schema/><table/><size_limit_lines/><interval/><timeout_days/></trans-log-table>
    <perf-log-table><connection/><schema/><table/><interval/><timeout_days/></perf-log-table>
    <channel-log-table><connection/><schema/><table/><timeout_days/></channel-log-table>
    <step-log-table><connection/><schema/><table/><timeout_days/></step-log-table>
    <metrics-log-table><connection/><schema/><table/><timeout_days/></metrics-log-table>
    </log>
    <maxdate><connection/><table/><field/><offset>0.0</offset><maxdiff>0.0</maxdiff></maxdate>
    <size_rowset>10000</size_rowset>
    <sleep_time_empty>50</sleep_time_empty>
    <sleep_time_full>50</sleep_time_full>
    <unique_connections>N</unique_connections>
    <feedback_shown>Y</feedback_shown>
    <feedback_size>50000</feedback_size>
    <using_thread_priorities>Y</using_thread_priorities>
    <shared_objects_file/>
    <capture_step_performance>N</capture_step_performance>
    <step_performance_capturing_delay>1000</step_performance_capturing_delay>
    <step_performance_capturing_size_limit>100</step_performance_capturing_size_limit>
    <dependencies/>
    <partitionschemas/>
    <slaveservers/>
    <clusterschemas/>
    <created_user>-</created_user>
    <created_date>2026/04/12 12:00:00.000</created_date>
    <modified_user>-</modified_user>
    <modified_date>2026/04/12 12:00:00.000</modified_date>
    <key_for_session_key/>
    <is_key_private>N</is_key_private>
  </info>
  <notepads/>
  {get_connection_xml()}
  <order>
    <hop>
      <from>CSV file input - Dataset History</from>
      <to>Table output - stg.UNIFIED_OS_ANALYTICS</to>
      <enabled>Y</enabled>
    </hop>
  </order>
  <step>
    <name>CSV file input - Dataset History</name>
    <type>CsvInput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <filename>${{Internal.Transformation.Filename.Directory}}/../dataset/unified_os_analytics_history.csv</filename>
    <filename_field/>
    <rownum_field/>
    <include_filename>N</include_filename>
    <separator>,</separator>
    <enclosure>"</enclosure>
    <header>Y</header>
    <buffer_size>50000</buffer_size>
    <lazy_conversion>N</lazy_conversion>
    <add_filename_result>N</add_filename_result>
    <parallel>N</parallel>
    <newline_possible>N</newline_possible>
    <format>mixed</format>
    <encoding>UTF-8</encoding>
    <fields>
      <field><name>observation_date</name><type>Date</type><format>yyyy-MM-dd</format><currency/><decimal/><group/><length>-1</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>product_name</name><type>String</type><format/><currency/><decimal/><group/><length>100</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>product_family</name><type>String</type><format/><currency/><decimal/><group/><length>100</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>client_name</name><type>String</type><format/><currency/><decimal/><group/><length>150</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>client_segment</name><type>String</type><format/><currency/><decimal/><group/><length>150</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>region_name</name><type>String</type><format/><currency/><decimal/><group/><length>100</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>vendor_name</name><type>String</type><format/><currency/><decimal/><group/><length>100</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>source_name</name><type>String</type><format/><currency/><decimal/><group/><length>100</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>metric_name</name><type>String</type><format/><currency/><decimal/><group/><length>100</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>metric_unit</name><type>String</type><format/><currency/><decimal/><group/><length>30</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>metric_value</name><type>Number</type><format/><currency/><decimal>.</decimal><group/><length>18</length><precision>4</precision><trim_type>both</trim_type></field>
      <field><name>observation_type</name><type>String</type><format/><currency/><decimal/><group/><length>50</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>quality_flag</name><type>String</type><format/><currency/><decimal/><group/><length>50</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>source_file</name><type>String</type><format/><currency/><decimal/><group/><length>255</length><precision>-1</precision><trim_type>both</trim_type></field>
      <field><name>raw_record_count</name><type>Integer</type><format/><currency/><decimal/><group/><length>-1</length><precision>-1</precision><trim_type>both</trim_type></field>
    </fields>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>208</xloc>
      <yloc>128</yloc>
      <draw>Y</draw>
    </GUI>
  </step>
  <step>
    <name>Table output - stg.UNIFIED_OS_ANALYTICS</name>
    <type>TableOutput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <connection>DW_InfraCore</connection>
    <schema>stg</schema>
    <table>UNIFIED_OS_ANALYTICS</table>
    <commit>1000</commit>
    <truncate>N</truncate>
    <ignore_errors>N</ignore_errors>
    <use_batch>Y</use_batch>
    <specify_fields>Y</specify_fields>
    <partitioning_enabled>N</partitioning_enabled>
    <partitioning_field/>
    <partitioning_daily>N</partitioning_daily>
    <partitioning_monthly>Y</partitioning_monthly>
    <tablename_in_field>N</tablename_in_field>
    <tablename_field/>
    <tablename_in_table>Y</tablename_in_table>
    <return_keys>N</return_keys>
    <return_field/>
    <fields>
      <field><column_name>ObservationDate</column_name><stream_name>observation_date</stream_name></field>
      <field><column_name>ProductName</column_name><stream_name>product_name</stream_name></field>
      <field><column_name>ProductFamily</column_name><stream_name>product_family</stream_name></field>
      <field><column_name>ClientName</column_name><stream_name>client_name</stream_name></field>
      <field><column_name>ClientSegment</column_name><stream_name>client_segment</stream_name></field>
      <field><column_name>RegionName</column_name><stream_name>region_name</stream_name></field>
      <field><column_name>VendorName</column_name><stream_name>vendor_name</stream_name></field>
      <field><column_name>SourceName</column_name><stream_name>source_name</stream_name></field>
      <field><column_name>MetricName</column_name><stream_name>metric_name</stream_name></field>
      <field><column_name>MetricUnit</column_name><stream_name>metric_unit</stream_name></field>
      <field><column_name>MetricValue</column_name><stream_name>metric_value</stream_name></field>
      <field><column_name>ObservationType</column_name><stream_name>observation_type</stream_name></field>
      <field><column_name>QualityFlag</column_name><stream_name>quality_flag</stream_name></field>
      <field><column_name>SourceFile</column_name><stream_name>source_file</stream_name></field>
      <field><column_name>RawRecordCount</column_name><stream_name>raw_record_count</stream_name></field>
    </fields>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>512</xloc>
      <yloc>128</yloc>
      <draw>Y</draw>
    </GUI>
  </step>
  <step_error_handling/>
  <slave-step-copy-partition-distribution/>
  <slave_transformation>N</slave_transformation>
  <attributes/>
</transformation>
"""
    with open(os.path.join(ETL_DIR, "Transform1.ktr"), "w", encoding="utf-8") as f:
        f.write(xml)

def generate_transform2():
    dims = [
        ("DIM_TIME", "SELECT DISTINCT ObservationDate, YEAR(ObservationDate) as CalendarYear, DATEPART(QUARTER, ObservationDate) as CalendarQuarter, MONTH(ObservationDate) as CalendarMonth, DAY(ObservationDate) as CalendarDay, DATENAME(MONTH, ObservationDate) as MonthName FROM stg.UNIFIED_OS_ANALYTICS WHERE ObservationDate IS NOT NULL;", [("ObservationDate", "ObservationDate")], ["CalendarYear", "CalendarQuarter", "CalendarMonth", "CalendarDay", "MonthName"]),
        ("DIM_PRODUCT", "SELECT DISTINCT ProductName, ProductFamily FROM stg.UNIFIED_OS_ANALYTICS;", [("ProductName", "ProductName"), ("ProductFamily", "ProductFamily")], []),
        ("DIM_CLIENT", "SELECT DISTINCT ClientName, ClientSegment FROM stg.UNIFIED_OS_ANALYTICS;", [("ClientName", "ClientName"), ("ClientSegment", "ClientSegment")], []),
        ("DIM_REGION", "SELECT DISTINCT RegionName FROM stg.UNIFIED_OS_ANALYTICS;", [("RegionName", "RegionName")], []),
        ("DIM_VENDOR", "SELECT DISTINCT VendorName FROM stg.UNIFIED_OS_ANALYTICS;", [("VendorName", "VendorName")], []),
        ("DIM_SOURCE", "SELECT DISTINCT SourceName FROM stg.UNIFIED_OS_ANALYTICS;", [("SourceName", "SourceName")], []),
        ("DIM_METRIC", "SELECT DISTINCT MetricName, MetricUnit, ObservationType FROM stg.UNIFIED_OS_ANALYTICS;", [("MetricName", "MetricName"), ("MetricUnit", "MetricUnit"), ("ObservationType", "ObservationType")], []),
    ]

    steps_xml = ""
    hops_xml = ""
    y_pos = 64

    for i, (dim_name, query, keys, updates) in enumerate(dims):
        in_name = f"Table input - {dim_name}"
        out_name = f"Insert / update {dim_name}"
        
        hops_xml += f"""
    <hop>
      <from>{in_name}</from>
      <to>{out_name}</to>
      <enabled>Y</enabled>
    </hop>"""

        keys_xml = ""
        for k_tbl, k_stream in keys:
            keys_xml += f"""
      <key>
        <name>{k_stream}</name>
        <field>{k_tbl}</field>
        <condition>=</condition>
        <name2/>
      </key>
      <value>
        <name>{k_tbl}</name>
        <rename>{k_stream}</rename>
        <update>N</update>
      </value>"""

        for upd in updates:
            keys_xml += f"""
      <value>
        <name>{upd}</name>
        <rename>{upd}</rename>
        <update>Y</update>
      </value>"""

        steps_xml += f"""
  <step>
    <name>{in_name}</name>
    <type>TableInput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <connection>DW_InfraCore</connection>
    <sql>{query}</sql>
    <limit>0</limit>
    <lookup/>
    <execute_each_row>N</execute_each_row>
    <variables_active>N</variables_active>
    <lazy_conversion_active>N</lazy_conversion_active>
    <cached_row_meta_active>N</cached_row_meta_active>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>176</xloc>
      <yloc>{y_pos}</yloc>
      <draw>Y</draw>
    </GUI>
  </step>
  <step>
    <name>{out_name}</name>
    <type>InsertUpdate</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <connection>DW_InfraCore</connection>
    <commit>100</commit>
    <update_bypassed>N</update_bypassed>
    <lookup>
      <schema>dim</schema>
      <table>{dim_name}</table>
{keys_xml}
    </lookup>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>464</xloc>
      <yloc>{y_pos}</yloc>
      <draw>Y</draw>
    </GUI>
  </step>"""
        y_pos += 80

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<transformation>
  <info>
    <name>Transformacion 2 Construccion de dimensiones</name>
    <description/>
    <extended_description/>
    <trans_version/>
    <trans_type>Normal</trans_type>
    <directory>/</directory>
    <parameters/>
    <log>
      <trans-log-table>
        <connection/>
        <schema/>
        <table/>
        <size_limit_lines/>
        <interval/>
        <timeout_days/>
      </trans-log-table>
    </log>
    <maxdate><connection/><table/><field/><offset>0.0</offset><maxdiff>0.0</maxdiff></maxdate>
    <size_rowset>10000</size_rowset>
    <sleep_time_empty>50</sleep_time_empty>
    <sleep_time_full>50</sleep_time_full>
    <unique_connections>N</unique_connections>
    <feedback_shown>Y</feedback_shown>
    <feedback_size>50000</feedback_size>
    <using_thread_priorities>Y</using_thread_priorities>
    <shared_objects_file/>
    <capture_step_performance>N</capture_step_performance>
    <step_performance_capturing_delay>1000</step_performance_capturing_delay>
    <step_performance_capturing_size_limit>100</step_performance_capturing_size_limit>
    <dependencies/>
    <partitionschemas/>
    <slaveservers/>
    <clusterschemas/>
    <created_user>-</created_user>
    <created_date>2026/04/12 12:00:00.000</created_date>
    <modified_user>-</modified_user>
    <modified_date>2026/04/12 12:00:00.000</modified_date>
    <key_for_session_key/>
    <is_key_private>N</is_key_private>
  </info>
  <notepads/>
  {get_connection_xml()}
  <order>{hops_xml}
  </order>
{steps_xml}
  <step_error_handling/>
  <slave-step-copy-partition-distribution/>
  <slave_transformation>N</slave_transformation>
  <attributes/>
</transformation>
"""
    with open(os.path.join(ETL_DIR, "Transform2.ktr"), "w", encoding="utf-8") as f:
        f.write(xml)

def generate_transform3():
    base_query = """
SELECT 
    t.TimeKey, p.ProductKey, cl.ClientKey, r.RegionKey,
    v.VendorKey, s.SourceKey, m.MetricKey,
    stg.MetricValue, stg.QualityFlag, stg.SourceFile, stg.RawRecordCount
FROM stg.UNIFIED_OS_ANALYTICS stg
INNER JOIN dim.DIM_TIME t ON t.ObservationDate = stg.ObservationDate
INNER JOIN dim.DIM_PRODUCT p ON p.ProductName = stg.ProductName AND p.ProductFamily = stg.ProductFamily
INNER JOIN dim.DIM_CLIENT cl ON cl.ClientName = stg.ClientName AND cl.ClientSegment = stg.ClientSegment
INNER JOIN dim.DIM_REGION r ON r.RegionName = stg.RegionName
INNER JOIN dim.DIM_VENDOR v ON v.VendorName = stg.VendorName
INNER JOIN dim.DIM_SOURCE s ON s.SourceName = stg.SourceName
INNER JOIN dim.DIM_METRIC m ON m.MetricName = stg.MetricName AND m.MetricUnit = stg.MetricUnit AND m.ObservationType = stg.ObservationType
"""
    query_history = base_query + " WHERE YEAR(stg.ObservationDate) &lt;= 2024"
    query_current = """
WITH RankedCurrent AS (
SELECT 
    t.TimeKey, p.ProductKey, cl.ClientKey, r.RegionKey,
    v.VendorKey, s.SourceKey, m.MetricKey,
    stg.MetricValue, stg.QualityFlag, stg.SourceFile, stg.RawRecordCount,
    ROW_NUMBER() OVER(
        PARTITION BY p.ProductKey, cl.ClientKey, r.RegionKey, v.VendorKey, s.SourceKey, m.MetricKey 
        ORDER BY t.ObservationDate DESC
    ) as rn
FROM stg.UNIFIED_OS_ANALYTICS stg
INNER JOIN dim.DIM_TIME t ON t.ObservationDate = stg.ObservationDate
INNER JOIN dim.DIM_PRODUCT p ON p.ProductName = stg.ProductName AND p.ProductFamily = stg.ProductFamily
INNER JOIN dim.DIM_CLIENT cl ON cl.ClientName = stg.ClientName AND cl.ClientSegment = stg.ClientSegment
INNER JOIN dim.DIM_REGION r ON r.RegionName = stg.RegionName
INNER JOIN dim.DIM_VENDOR v ON v.VendorName = stg.VendorName
INNER JOIN dim.DIM_SOURCE s ON s.SourceName = stg.SourceName
INNER JOIN dim.DIM_METRIC m ON m.MetricName = stg.MetricName AND m.MetricUnit = stg.MetricUnit AND m.ObservationType = stg.ObservationType
WHERE YEAR(stg.ObservationDate) &gt;= 2025
)
SELECT TimeKey, ProductKey, ClientKey, RegionKey, VendorKey, SourceKey, MetricKey, MetricValue, QualityFlag, SourceFile, RawRecordCount 
FROM RankedCurrent 
WHERE rn = 1
"""

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<transformation>
  <info>
    <name>Transformacion 3 Carga de hechos</name>
    <description/>
    <extended_description/>
    <trans_version/>
    <trans_type>Normal</trans_type>
    <directory>/</directory>
    <parameters/>
    <log>
      <trans-log-table>
        <connection/>
        <schema/>
        <table/>
        <size_limit_lines/>
        <interval/>
        <timeout_days/>
      </trans-log-table>
    </log>
    <maxdate><connection/><table/><field/><offset>0.0</offset><maxdiff>0.0</maxdiff></maxdate>
    <size_rowset>10000</size_rowset>
    <sleep_time_empty>50</sleep_time_empty>
    <sleep_time_full>50</sleep_time_full>
    <unique_connections>N</unique_connections>
    <feedback_shown>Y</feedback_shown>
    <feedback_size>50000</feedback_size>
    <using_thread_priorities>Y</using_thread_priorities>
    <shared_objects_file/>
    <capture_step_performance>N</capture_step_performance>
    <step_performance_capturing_delay>1000</step_performance_capturing_delay>
    <step_performance_capturing_size_limit>100</step_performance_capturing_size_limit>
    <dependencies/>
    <partitionschemas/>
    <slaveservers/>
    <clusterschemas/>
    <created_user>-</created_user>
    <created_date>2026/04/12 12:00:00.000</created_date>
    <modified_user>-</modified_user>
    <modified_date>2026/04/12 12:00:00.000</modified_date>
    <key_for_session_key/>
    <is_key_private>N</is_key_private>
  </info>
  <notepads/>
  {get_connection_xml()}
  <order>
    <hop>
      <from>Table input - Hechos History</from>
      <to>Table output - FACT_ANALYTICS_HISTORY</to>
      <enabled>Y</enabled>
    </hop>
    <hop>
      <from>Table input - Hechos Current</from>
      <to>Table output - FACT_ANALYTICS_CURRENT</to>
      <enabled>Y</enabled>
    </hop>
  </order>
  
  <step>
    <name>Table input - Hechos History</name>
    <type>TableInput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <connection>DW_InfraCore</connection>
    <sql>{query_history}</sql>
    <limit>0</limit>
    <lookup/>
    <execute_each_row>N</execute_each_row>
    <variables_active>N</variables_active>
    <lazy_conversion_active>N</lazy_conversion_active>
    <cached_row_meta_active>N</cached_row_meta_active>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>208</xloc>
      <yloc>96</yloc>
      <draw>Y</draw>
    </GUI>
  </step>
  <step>
    <name>Table output - FACT_ANALYTICS_HISTORY</name>
    <type>TableOutput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <connection>DW_InfraCore</connection>
    <schema>fact</schema>
    <table>FACT_ANALYTICS_HISTORY</table>
    <commit>1000</commit>
    <truncate>N</truncate>
    <ignore_errors>N</ignore_errors>
    <use_batch>Y</use_batch>
    <specify_fields>Y</specify_fields>
    <partitioning_enabled>N</partitioning_enabled>
    <partitioning_field/>
    <partitioning_daily>N</partitioning_daily>
    <partitioning_monthly>Y</partitioning_monthly>
    <tablename_in_field>N</tablename_in_field>
    <tablename_field/>
    <tablename_in_table>Y</tablename_in_table>
    <return_keys>N</return_keys>
    <return_field/>
    <fields>
      <field><column_name>TimeKey</column_name><stream_name>TimeKey</stream_name></field>
      <field><column_name>ProductKey</column_name><stream_name>ProductKey</stream_name></field>
      <field><column_name>ClientKey</column_name><stream_name>ClientKey</stream_name></field>
      <field><column_name>RegionKey</column_name><stream_name>RegionKey</stream_name></field>
      <field><column_name>VendorKey</column_name><stream_name>VendorKey</stream_name></field>
      <field><column_name>SourceKey</column_name><stream_name>SourceKey</stream_name></field>
      <field><column_name>MetricKey</column_name><stream_name>MetricKey</stream_name></field>
      <field><column_name>MetricValue</column_name><stream_name>MetricValue</stream_name></field>
      <field><column_name>QualityFlag</column_name><stream_name>QualityFlag</stream_name></field>
      <field><column_name>SourceFile</column_name><stream_name>SourceFile</stream_name></field>
      <field><column_name>RawRecordCount</column_name><stream_name>RawRecordCount</stream_name></field>
    </fields>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>512</xloc>
      <yloc>96</yloc>
      <draw>Y</draw>
    </GUI>
  </step>

  <step>
    <name>Table input - Hechos Current</name>
    <type>TableInput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <connection>DW_InfraCore</connection>
    <sql>{query_current}</sql>
    <limit>0</limit>
    <lookup/>
    <execute_each_row>N</execute_each_row>
    <variables_active>N</variables_active>
    <lazy_conversion_active>N</lazy_conversion_active>
    <cached_row_meta_active>N</cached_row_meta_active>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>208</xloc>
      <yloc>192</yloc>
      <draw>Y</draw>
    </GUI>
  </step>
  <step>
    <name>Table output - FACT_ANALYTICS_CURRENT</name>
    <type>TableOutput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <connection>DW_InfraCore</connection>
    <schema>fact</schema>
    <table>FACT_ANALYTICS_CURRENT</table>
    <commit>1000</commit>
    <truncate>N</truncate>
    <ignore_errors>N</ignore_errors>
    <use_batch>Y</use_batch>
    <specify_fields>Y</specify_fields>
    <partitioning_enabled>N</partitioning_enabled>
    <partitioning_field/>
    <partitioning_daily>N</partitioning_daily>
    <partitioning_monthly>Y</partitioning_monthly>
    <tablename_in_field>N</tablename_in_field>
    <tablename_field/>
    <tablename_in_table>Y</tablename_in_table>
    <return_keys>N</return_keys>
    <return_field/>
    <fields>
      <field><column_name>TimeKey</column_name><stream_name>TimeKey</stream_name></field>
      <field><column_name>ProductKey</column_name><stream_name>ProductKey</stream_name></field>
      <field><column_name>ClientKey</column_name><stream_name>ClientKey</stream_name></field>
      <field><column_name>RegionKey</column_name><stream_name>RegionKey</stream_name></field>
      <field><column_name>VendorKey</column_name><stream_name>VendorKey</stream_name></field>
      <field><column_name>SourceKey</column_name><stream_name>SourceKey</stream_name></field>
      <field><column_name>MetricKey</column_name><stream_name>MetricKey</stream_name></field>
      <field><column_name>MetricValue</column_name><stream_name>MetricValue</stream_name></field>
      <field><column_name>QualityFlag</column_name><stream_name>QualityFlag</stream_name></field>
      <field><column_name>SourceFile</column_name><stream_name>SourceFile</stream_name></field>
      <field><column_name>RawRecordCount</column_name><stream_name>RawRecordCount</stream_name></field>
    </fields>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>512</xloc>
      <yloc>192</yloc>
      <draw>Y</draw>
    </GUI>
  </step>

  <step_error_handling/>
  <slave-step-copy-partition-distribution/>
  <slave_transformation>N</slave_transformation>
  <attributes/>
</transformation>
"""
    with open(os.path.join(ETL_DIR, "Transform3.ktr"), "w", encoding="utf-8") as f:
        f.write(xml)

if __name__ == "__main__":
    generate_job()
    generate_transform1()
    generate_transform2()
    generate_transform3()
    print("Files generated successfully.")
