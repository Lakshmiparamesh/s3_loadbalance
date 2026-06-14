import json
import boto3
import urllib.parse
from datetime import datetime

s3_client = boto3.client('s3')
logs_client = boto3.client('logs')

def lambda_handler(event, context):
    log_group_name = '/aws/s3/demo-s3-lakshmi'  
    log_stream_name = f"s3-access-logs-{datetime.now().strftime('%Y-%m-%d')}"
    
    # Create log stream if it doesn't exist
    try:
        logs_client.create_log_stream(
            logGroupName=log_group_name,
            logStreamName=log_stream_name
        )
    except logs_client.exceptions.ResourceAlreadyExistsException:
        pass
    
    # Process S3 event
    for record in event['Records']:
        # Get bucket and object info
        bucket = record['s3']['bucket']['name']
        key = urllib.parse.unquote_plus(record['s3']['object']['key'], encoding='utf-8')
        event_time = record['eventTime']
        event_name = record['eventName']
        
        # Get object details
        try:
            response = s3_client.head_object(Bucket=bucket, Key=key)
            file_size = response['ContentLength']
            file_type = response['ContentType']
        except Exception as e:
            file_size = 'Unknown'
            file_type = 'Unknown'
        
        # Create log message
        log_message = {
            'timestamp': event_time,
            'bucket': bucket,
            'key': key,
            'event': event_name,
            'file_size_bytes': file_size,
            'file_type': file_type,
            'requester': context.invoked_function_arn
        }
        
        # Send to CloudWatch
        logs_client.put_log_events(
            logGroupName=log_group_name,
            logStreamName=log_stream_name,
            logEvents=[{
                'timestamp': int(datetime.now().timestamp() * 1000),
                'message': json.dumps(log_message, indent=2)
            }]
        )
    
    return {
        'statusCode': 200,
        'body': json.dumps('Logs sent to CloudWatch successfully!')
    }