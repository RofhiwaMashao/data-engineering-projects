import os
import pandas as pd
import numpy as np
import sqlalchemy 
from datetime import datetime, timedelta, timezone
from helpers.logger import logger
from dotenv import load_dotenv
load_dotenv()
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import smtplib
import socket
from helpers.connectors import engine_from_postgres

execDir = os.path.abspath('')

def updateControl(control_type, DML_function, fileLoc=None, connection_object=None, record_id=None, records=None,query=None,
                  parameters='',inserted_to=None, error_msg=None,records_extracted=None,records_loaded=None, **API_kwargs):
    '''After certain processes have been completed or failed, we want to update the control/reference tables with stats
    and record transaction details.
    
    :param control_type: Type of control table to update. Types are "API", "eMAIL", "Error", and "File
    :type control_type: Str

    :param DML_function: Type of operation that will be performed. Operations are "insert", "update", "delete"
    :type DML_function:Str

    :param fileloc: Reference file location (imported or captured file location)
    :type fileloc: Str

    :param connection_object: For "SQL" types, the connection object to be used when fetching the records.
                              Connection objects can be from SQLAlchemy or another ODBC provider
    :type connection_object: Str

    :param record_id: Record that will be updated. Applicable on "delete", and "update" DML_functions only
    :type record_id: Int

    :param records: Number of records captured or inserted
    :type records: Int

    :param inserted_to: Table records have been inserted or loaded to.
    :type inserted_to: Str
    
    :param error_msg: When logging errors to error control, provide the error raised here.
    :type error_msg: Str
    
    :param API_kwargs: Dictionary of additional API specific parameters that are stored in the control table.
                       Values in this key/value pair include:
                       - api_end_point (http://some.domain/api/function)
                       - api_method (GET, POST, PUT, etc.)
                       - api_function ('users/list', 'departmet/list', 'analytics/users/details/jobs', etc.)
                       - api_filters (StartDate=, EndDate=, CampaignID=, SkillName=, etc.)
    :type API_kwargs: Dict

    :returns: Record ID when inserting
              None on everything else
    :rtype: Int/None

    '''

    if (control_type=="File"):
        if (DML_function=="insert"):
            sqlQryFile = execDir + "/sql/FileInsert.sql"
            with connection_object.connect() as conn:
                transact = conn.begin()
                try:
                    logger.info("Updating %s control table..." % control_type)
                    with open(sqlQryFile, 'r') as qry:
                        stmnt = sqlalchemy.text(qry.read() % (
                            "'" + os.getenv("JOBSPECIFICCLIENT") + "'",
                            "'" + os.getenv("JOBPROCNAME") + "'",
                            "'" + "Python_Anaconda" + "'",
                            "'" + os.getenv("DEPLOYMENTNAME") + "'",
                            "'" + fileLoc  + "'"))
                        conn.execute(stmnt)

                except Exception as e:
                    logger.error(e)
                    transact.rollback()
                    raise
                else:
                    transact.commit()
                    inserted_id = conn.execute("SELECT SCOPE_IDENTITY()")
                    result = inserted_id.fetchone()
                    return result

        elif (DML_function=="update" and isinstance(record_id,int)):
            sqlQryFile = execDir + "/sql/FileUpdate.sql"
            with connection_object.connect() as conn:
                    transact = conn.begin()
                    try:
                        logger.info(f"Updating %s control table..." % (control_type, record_id))
                        with open(sqlQryFile, 'r') as qry:
                            stmnt = sqlalchemy.text(qry.read() % (
                                records,
                                "'" + inserted_to + "'",
                                "'" + "Completed" + "'",
                                record_id
                            ))
                            conn.execute(stmnt)

                    except Exception as e:
                        logger.error(e)
                        transact.rollback()
                        raise
                    else:
                        transact.commit()

        elif (DML_function=="update_NoData" and isinstance(record_id,int)):
            sqlQryFile = execDir + "/sql/FileUpdate.sql"
            with connection_object.connect() as conn:
                transact = conn.begin()
                try:
                    logger.info(f"Updating %s control table..." % (control_type, record_id))
                    with open(sqlQryFile, 'r') as qry:
                        stmnt = sqlalchemy.text(qry.read() % (
                            records,
                            "'" + inserted_to + "'",
                            "'" + "NoData" + "'",
                            record_id
                        ))
                        conn.execute(stmnt)

                except Exception as e:
                    logger.error(e)
                    transact.rollback()
                    raise

                else:
                    transact.commit()

        elif (DML_function=="update_Invalid" and isinstance(record_id,int)):
            sqlQryFile = execDir + "/sql/FileUpdate.sql"
            with connection_object.connect() as conn:
                transact = conn.begin()
                try:
                    logger.info(f"Updating %s control table..." % (control_type,record_id))
                    with open(sqlQryFile, 'r') as qry:
                        stmnt = sqlalchemy.text(qry.read() %(
                            records,
                            "'" + inserted_to + "'",
                            "'" + "Invalid" + "'",
                            record_id
                        ))
                        conn.execute(stmnt)

                except Exception as e:
                    logger.error(e)
                    transact.rollback()
                    raise

                else:
                    transact.commit()

        elif (DML_function=="delete"):
            print("Delete DML not implemented")

        else:
            raise Exception("Incorrect or invalid parameters supplied or invalid record id supplied when specifying updates," \
            "please try again")

    elif (control_type=="Error"):
        if (DML_function=="insert" and isinstance(error_msg, str)):
            sqlQryFile = execDir + "/sql/ErrorInsert.sql"
            with connection_object.connect() as conn:
                transact = conn.begin()
                try:
                    logger.info("Updating %s control table..." % control_type)
                    with open(sqlQryFile, 'r') as qry:
                        stmnt = sqlalchemy.text(qry.read() % (
                            "'" + os.getenv("JOBPROCNAME") + "'",
                            "'" + "File_control" + "'",
                            record_id,
                            1,
                            "'" + error_msg  + "'",
                            "'" + "Pending Resolution" + "'"))
                        result = conn.execute(stmnt).fetchone()
                except Exception as e:
                    logger.error(e)
                    transact.rollback()
                    raise
                else:
                    transact.commit()
                    return result

    elif (control_type=="API"):
        if (DML_function=="insert"):
            sqlQryFile = execDir + "/sql/APIInsert.sql"
            with connection_object.connect() as conn:
                transact = conn.begin()
                try:
                    logger.info("Updating %s control table..." % control_type)
                    with open(sqlQryFile, 'r') as qry:
                        stmnt = sqlalchemy.text(qry.read() % (
                            "'" + os.getenv("JOBSPECIFICCLIENT") + "'",
                            "'" + os.getenv("JOBPROCNAME") + "'",
                            "'" + "Python_Anaconda" + "'",
                            "'" + os.getenv("DEPLOYMENTNAME") + "'",
                            "'" + API_kwargs.get('api_end_point', '') + "'",
                            "'" + API_kwargs.get('api_method', '') + "'",
                            "'" + API_kwargs.get('api_function', '') + "'",
                            "'" + API_kwargs.get('api_filters', '') + "'",
                            "'" + "Processing" + "'"))
                        conn.execute(stmnt)
                except Exception as e:
                    logger.error(e)
                    transact.rollback()
                    raise
                else:
                    transact.commit()
                    inserted_id = conn.execute("SELECT SCOPE_IDENTITY()")
                    result = inserted_id.fetchone()
                    return result
            
        elif (DML_function=="update" and isinstance(record_id, int)):
            sqlQryFile = execDir + "/sql/APIUpdate.sql"
            with connection_object.connect() as conn:
                transact = conn.begin()
                try:
                    logger.info("Updating %s control table record %s" % (control_type, record_id))
                    with open(sqlQryFile, 'r') as qry:
                        stmnt = sqlalchemy.text(qry.read() % (
                            records,
                            "'" + inserted_to + "'",
                            "'" + "Completed" + "'",
                            record_id))
                        conn.execute(stmnt)
                except Exception as e:
                    logger.error(e)
                    transact.rollback()
                    raise
                else:
                    transact.commit()

    elif (control_type=="SQL"):
        if (DML_function=="insert"):
            sqlQryFile = execDir + "/sql/SQLInsert.sql"
            with connection_object.connect() as conn:
                transact = conn.begin()
                try:
                    logger.info("Updating %s control table..." % control_type)
                    with open(sqlQryFile, 'r') as qry:
                        stmnt = sqlalchemy.text(qry.read() % (
                            "'" + os.getenv("JOBSPECIFICCLIENT") + "'",
                            "'" + os.getenv("JOBPROCNAME") + "'",
                            "'" + "Python_Anaconda" + "'",
                            "'" + os.getenv("DEPLOYMENTNAME") + "'",
                            "'" + query + "'",
                            "'" + "Processing" + "'"))
                        inserted_id=conn.execute(stmnt)
                except Exception as e:
                    logger.error(e)
                    transact.rollback()
                    raise
                else:
                    transact.commit()
                    #inserted_id = conn.execute("SELECT SCOPE_IDENTITY()")
                    result = inserted_id.fetchone()
                    return result
                
        elif (DML_function=="update" and isinstance(record_id, int)):
            sqlQryFile = execDir + "/sql/SQLUpdate.sql"
            with connection_object.connect() as conn:
                transact = conn.begin()
                try:
                    logger.info("Updating %s control table record %s" % (control_type, record_id))
                    updated_on_timestamp = datetime.today().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
                    with open(sqlQryFile, 'r') as qry:
                        stmnt = sqlalchemy.text(qry.read() % (
                            records_extracted,
                            records_loaded,
                            "'" + inserted_to + "'",
                            "'" + "Completed" + "'",
                            "'" + updated_on_timestamp + "'",
                            "'" + parameters + "'",
                            record_id))
                        conn.execute(stmnt)
                except Exception as e:
                    logger.error(e)
                    transact.rollback()
                    raise
                else: 
                    transact.commit()
                
        elif (DML_function=="update" and isinstance(record_id, int)):
            print("Update DML not implemented on this table")
                    
        elif (DML_function=="delete"):
            print("Delete DML not implemented")
            
    else:
        raise Exception("Incorrect or invalid parameters supplied or invalid record id supplied when specifying updates, please try again")

def getDataFrame(source_type, path, ext=None, connection_object=None, skip_rows=0,sheet_name=None,engine=None,record_id=None,
                 sep=',',operation=None, spark_session=None, jdbc_url=None, jdbc_driver=None, jdbc_properties=None,**kwargs):
    """Return a dataframe from a given source type and path reference

    :param source_type: Specify the dataframe source type. Options are "File" or "SQL"
    :type source_type: Str
    
    :param path: Specify the path to the source. 
                 For "File" types, this is the path to the file.
                 For "SQL" types, this is the path to the SQL script that will fetch the records.
    :type path: Str
    
    :param ext: Specify the file type (extension) of the source file
                Options are "CSV" and "XLS"
                "XLS" processes both .xls and .xlsx files
    :type ext: Str
    
    :param connection_object: For "SQL" types, the connection object to be used when fetching the records.
                               Connection objects can be from SQLAlchemy or another ODBC provider
    :type connection_object: Str
    
    :returns: DataFrame containing the records from the source
    :rtype: Pandas.DataFrame
    
    """
   
        
    if engine=="pandas":
            if (source_type=='File' and isinstance(ext, str) and ext in ["XLS","XLSX"]):
                try:
                    fileDF= pd.read_excel(path, skiprows=skip_rows,sheet_name=sheet_name)
                    logger.info("Creating source file dataframe...")
                except Exception as e:
                    logger.error(e)
                    updateControl(
                        control_type="Error",
                        DML_function="insert",
                        connection_object=connection_object,
                        record_id= int(*record_id),
                        error_msg=str(e).replace(r"'",r"''")
                    )
                    raise
                else:
                    return fileDF

            elif (source_type=='File' and isinstance(ext, str) and ext=="CSV"):
                try:
                    fileDF = pd.read_csv(path, skiprows=skip_rows, sheet_name=sheet_name)
                    logger.info("Creating source file dataframe...")
                except Exception as e:
                    logger.error(e)
                    updateControl(
                        control_type="Error",
                        DML_function="insert",
                        connection_object=connection_object,
                        record_id=int(*record_id),
                        error_msg=str(e).replace(r"'",r"''")
                    )
                    raise
                else:
                    return fileDF
            elif (source_type=="SQL"):
                try:
                    with open(path, 'r') as qry:
                        logger.info("Creating destination datastore dataframe...")
                        sqlDF = pd.read_sql_query(qry.read(), connection_object)
                except Exception as e:
                    logger.error(e)
                    updateControl(
                        control_type="Error",
                        DML_function="insert",
                        connection_object=connection_object,
                        record_id=int(*record_id),
                        error_msg=str(e).replace(r"'",r"''")
                    )
                    raise
                else:
                    return sqlDF
            else:
                logger.warning("Invalid or unknown source specified. Valid sources are 'File' or 'SQL'. Please try again.")
                
    elif engine=="pyspark":
            if spark_session is None:
                raise ValueError("spark_session must be provided when engine is 'pyspark'")
            
            if (source_type == 'File' and isinstance(ext, str) and ext=="CSV"):
                try:
                    fileDF = spark_session.read \
                        .option("header", "true") \
                        .option("inferSchema", "true") \
                        .csv(path)
                        
                    logger.info("Creating source file dataframe...")
                    
                except Exception as e:
                    logger.error(e)
                    updateControl(
                        control_type="Error",
                        DML_function="insert",
                        connection_object=connection_object,
                        record_id=int(*record_id),
                        error_msg=str(e).replace(r"'",r"''")
                    )
                    raise
                else:
                    return fileDF
            
            elif (source_type == "SQL"):
                    try:
                        with open(path, 'r') as qry:
                            logger.info("Creating destination datastore dataframe...")
                            sqlDF = spark_session.read \
                                .format("jdbc")\
                                .option("url", jdbc_url) \
                                .option("query", qry.read()) \
                                .options(**jdbc_properties) \
                                .load()
                    except Exception as e:
                        logger.error(e)
                        updateControl(
                            control_type="Error",
                            DML_function="insert",
                            connection_object=connection_object,
                            record_id=int(*record_id),
                            error_msg=str(e).replace(r"'",r"''")
                        )
                        raise
                    
                    else:
                        return sqlDF
            else:
                logger.warning("Invalid or unknown source specified. Valid sources are 'File' or 'SQL'. Please try again.")

def col_checks(df_dest, df_source, skip_cols=None):
    '''Checks where there have been anay columns added or removed between
    source and destination data frames
    
    :param df_dest: Established schema we are comparing our new import to
    :type df_dest: pandas.dataframe
    
    :param df_source: New source schema we want to check before importing
    :type df_source: pandas.dataframe
    
    :param skip_cols: Columns that should not be used in comparison checks between data frames
    :param skip_cols: string or list()
    
    :returns: Dictionary with the results for each comparison
    :rtype: dict()
    '''
    logger.info("Sense check (columns)...")

    result = dict()

    # Some columns from the database may be excluded
    if (isinstance(skip_cols, str) or isinstance(skip_cols, list)):
        df_dest = df_dest.drop(skip_cols, axis=1)
        
    elif(isinstance(skip_cols, str) or isinstance(skip_cols, list)):
        df_dest = df_dest.drop(*skip_cols)

    # Convert dataframe columns to sets
    destination_schema =  set(df_dest.columns)
    source_schema = set(df_source.columns)

    # Compare using set() and capture results
    missing = list(sorted(destination_schema - source_schema))
    result['missing'] = missing

    new = list(sorted(source_schema - destination_schema))
    result['new'] = new

    # How many columns match
    matched_col = len(list(destination_schema.intersection(source_schema)))
    result['matched'] = matched_col

    logger.info("...Results: %s", result)
    del df_dest
    del df_source
    return result

def sendMail(to, subject, body, msg_type='plain', priority=3):
    '''Send email notification via SSL/TLS on triggered events
    
    :param to: Email address string, with recipients seperated by a comma. i.e. "abc@na.com, dce@na.com"
    :type to: string
    
    :param subject: Email subject line
    :type subject: string
    
    :param body: Email message body
    :type body: string
    
    :param msg_type: Determines the MIME message type. Types can be 'plain' or 'html' (if formatted correctly using HTML tags)
    :type msg_type: string
    
    :param priority: Email priority to be assigned from 1(Highest) to 5(Lowest), defaults to 3
    :type priority: int
    
    :returns: None
    '''
    load_dotenv()

    logger.info("Sending email...")

    # Prepare messaging parameters
    msg = MIMEMultipart()
    msg['From'] = os.getenv("SENDMAILACCOUNT")
    msg['To'] = to
    msg['Subject'] = subject
    msg['X-Priority'] = str(priority)
    msg.attchh(MIMEText(body, msg_type))

    def mailProtocol():
        logger.info('connecting to smtplib')
        socket.setdefaulttimeout(int(os.getenv("TIMEOUT")))
        connect = smtplib.SMTP(host= os.getenv("SEBDMAILHOST"), port = os.getenv("SENDMAILPORT"))
        logger.info('connected to office365')
        connect.starttls()
        logger.info('starttls finished...')
        connect.login(os.getenv("SENDMAILACCOUNT"), os.getenv("SENDMAILPASS"))
        logger.info('logged in')
        connect.send_message(msg)
        logger.info("... Message sent")
        connect.quit()

    max_retries = 2
    retry_count = 0

    while retry_count < max_retries:
        try:
            mailProtocol()
            break 
        except Exception as e:
            logger.error(e)
            retry_count += 1
            if retry_count < max_retries:
                logger.info(f"Retrying... (Attempt {retry_count}/{max_retries})")
            else:
                logger.info("Max retry limit reached. Passing.")

    if retry_count == max_retries:
        logger.info("Exceeded maximum retries. Passing.")
        updateControl(
                control_type="Error",
                DML_function="insert",
                connection_object=engine_from_postgres,
                record_id=0,
                error_msg="sendMail - Exceeded maximum retries. Passing."
            )

