#!/usr/bin/python
##############################################################################
# Goal: oneM2M requests for Quality of Data demonstration
# contributor:
# Thierry Monteil (thierry.monteil@irit.fr)
#
# Based on simple_om2m.py created by:
#   Ahmad Abbas (ahmad.abbas@eglobalmark.com)
#   Thierry Monteil (thierry.monteil@irit.fr)
#
# licence: common creative - Attribution 4.0 International (CC BY 4.0)
#############################################################################

import sys
import requests
import json
import random
import time
import uuid
from datetime import datetime,timedelta, timezone
#ACME
CSE_URL="http://127.0.0.1:8080/~/id-in/cse-in"
ORIGIN="CMonApp"
DEBUG_RESPONSE=0

EXPECTED_INTERVAL=2 # Expected sampling period, in seconds.
N_EXPECTED = 8 # Number of completed intervals to assess.
EVALUATION_INTERVAL = 2 # Seconds between evaluations.
# Align slot boundaries with the actual sensor sampling schedule.
SAMPLING_ORIGIN = datetime(1970, 1, 1, tzinfo=timezone.utc)



def handleResponse(r):
    if DEBUG_RESPONSE ==1 :
        print (r.status_code)
        print (r.headers)
        print (r.text)
        
############################
###    Create an <AE>    ###
############################
def createAE(origin,CSEurl,api_value,rn_value):
    payload = '{ \
        "m2m:ae": { \
        "api": "'+api_value+'", \
        "srv":["3"],\
        "rr": true,\
        "rn": "'+rn_value+'"\
        } \
    }'
    _headers =   {'X-M2M-Origin': origin,'X-M2M-RI': 'req1','X-M2M-RVI': '3','Content-Type': 'application/json;ty=2','Accept': 'application/json'}

    json.dumps(json.loads(payload,strict=False), indent=4)
    r = requests.post(CSEurl.strip(),data=payload,headers=_headers)
    handleResponse(r)
    return r;
    
############################
###    Delete an <AE>    ###
############################
def deleteAE(origin, CSEurl,api_value,rn_value):
    payload = ''
    _headers =   {'X-M2M-Origin': origin ,'X-M2M-RI': 'req1', 'X-M2M-RVI': '3','Content-Type': 'application/json'}
    r = requests.delete((CSEurl+'/'+rn_value).strip(),headers=_headers)
    handleResponse(r)
    return r;

###############################
###	Create a <Container>	###
###############################
def createContainer(origin,AEurl,rn_value):
	payload = '{ \
	    "m2m:cnt": { \
            "rn": "'+rn_value+'" \
	    } \
	}'
	_headers =   {'X-M2M-Origin': origin,'X-M2M-RI': 'req1', 'X-M2M-RVI': '3','Content-Type': 'application/json;ty=3'}
	json.dumps(json.loads(payload,strict=False), indent=4)
	r = requests.post(AEurl.strip(),data=payload,headers=_headers)
	handleResponse(r)
	return r;

###################################
###    Delete an <Container>    ###
###################################
def deleteContainer(origin,CSEurl,api_value,rn_value):
    payload = ''
    _headers =   {'X-M2M-Origin': origin,'X-M2M-RI': 'req1', 'X-M2M-RVI': '3','Content-Type': 'application/json'}
    r = requests.delete((CSEurl+'/'+rn_value).strip(),headers=_headers)
    handleResponse(r)
    return r;
    
###############################################################
###	Create a <ContentInstance> with mandatory attributes	###
###############################################################
def createContentInstance(origin,CONurl,con_value):

	payload = '{ \
	    "m2m:cin": { \
	    "con": "'+str(con_value)+'" \
	    } \
	}'
	_headers =   {'X-M2M-Origin': origin,'X-M2M-RI': 'req1', 'X-M2M-RVI': '3','Content-Type': 'application/json;ty=4'}
	json.dumps(json.loads(payload,strict=False), indent=4)
	r = requests.post(CONurl.strip(),data=payload,headers=_headers)
	handleResponse(r)
	return r;


##################################################
###   Creation of Quality data architecture    ###
##################################################
def Create_QoD_architecture(origin,CSEurl,api_value):
    #create the AE
    createAE(origin,CSEurl,api_value,"SensorApp")
    # create the containers
    createContainer(origin,CSEurl+"/SensorApp","Temperature")
    createContainer(origin,CSEurl+"/SensorApp/Temperature","DataQuality")
    createContainer(origin,CSEurl+"/SensorApp/Temperature/DataQuality","QoD_Contextual")
    createContainer(origin,CSEurl+"/SensorApp/Temperature/DataQuality/QoD_Contextual","Timeless")
    createContainer(origin,CSEurl+"/SensorApp/Temperature/DataQuality/QoD_Contextual","Coverage")
        
        
    
################################################################################
### Timeless scenario                 ###
################################################################################
def Test_Timeless(origin,CSEurl):
    # simulate the post of temperature and calcul of timeless
    neg=1;
    for i in range(10):
        # post a new sensor value
        createContentInstance(origin,CSEurl+"/SensorApp/Temperature",30+i)
        time.sleep(EXPECTED_INTERVAL+(i%3*neg))
        neg=neg*(-1)
        
        # 1. Retrieve the latest content instance.
        _headers =   {'X-M2M-Origin': origin,'X-M2M-RI': 'req1', 'X-M2M-RVI': '3','Accept': 'application/json'}
        # get the last date of sensor value
        response = requests.get(CSEurl+"/SensorApp/Temperature/la",headers=_headers)
        response.raise_for_status()
        cin = response.json()["m2m:cin"]
       
        # 2. Calculate freshness from the CIN creation time (UTC).
        last = datetime.fromisoformat(cin["ct"])
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        age = (now - last).total_seconds()
        freshness = age / EXPECTED_INTERVAL
        print("freshness: "+str(freshness))
       
        # 3. Publish the evaluation of freshness as a new content instance
        createContentInstance(origin,CSEurl+"/SensorApp/Temperature/DataQuality/QoD_Contextual/Timeless",freshness)


##############################################
### support function for date              ###
##############################################
def parse_timestamp(value):
    t = datetime.fromisoformat(value)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)

##############################################
### support function for oneM2M headers     ###
##############################################
def headers(resource_type=None):
    h = {
        "Accept": "application/json",
        "X-M2M-Origin": ORIGIN,
        "X-M2M-RI": uuid.uuid4().hex,
        "X-M2M-RVI": "4",
    }
    if resource_type is not None:
        h["Content-Type"] = f"application/json;ty={resource_type}"
    return h
    
    
##############################################
### compute the coverage                  ###
##############################################
def compute_coverage(instances, start, period, expected):
    # Calculate coverage of half-open intervals [start, end).
    end = start + timedelta(seconds=period * expected)
    slots = [0] * expected
    for cin in instances:
        timestamp = parse_timestamp(cin["ct"])
        if start <= timestamp < end:
            index = int((timestamp - start).total_seconds() // period)
            slots[index] += 1
    covered = sum(n > 0 for n in slots)
    missing = [
        (start + timedelta(seconds=i * period)).isoformat()
        for i, n in enumerate(slots) if n == 0
    ]
    return (covered / expected)
     

################################################################################
### Coverage scenario                 ###
################################################################################
def Test_Coverage(origin,DATA_URL,NOK):
    #0. create sample
    for i in range(10):
        # post a new sensor value
        if(NOK):
            if(i%2):
                createContentInstance(origin,DATA_URL,30+i)
        else :
            createContentInstance(origin,DATA_URL,30+i)
        time.sleep(EXPECTED_INTERVAL)
    
    # 1. Select the most recent N_EXPECTED completed sampling intervals.
    now = datetime.now(timezone.utc)
    elapsed = (now - SAMPLING_ORIGIN).total_seconds()
    end = SAMPLING_ORIGIN + timedelta(seconds=(elapsed // EXPECTED_INTERVAL) * EXPECTED_INTERVAL)
    start = end - timedelta(seconds=N_EXPECTED * EXPECTED_INTERVAL)
    
    # 2. Retrieve the container and its direct children.
    response = requests.get(
        DATA_URL, headers=headers(),
        params={"rcn": 4, "lvl": 1}, timeout=15
    )
    response.raise_for_status()
    container = response.json()["m2m:cnt"]
    instances = container.get("m2m:cin", [])
    
    # Avoid reporting missing slots if retrieval was incomplete.
    if not isinstance(instances, list) or len(instances) != int(container["cni"]):
        raise ValueError("Incomplete CIN retrieval; check access and pagination.")
    if len({cin["ri"] for cin in instances}) != len(instances):
        raise ValueError("Repeated resource IDs in retrieval response.")
    
    # 3. Compute coverage of the stored observations.
    result = compute_coverage(instances, start, EXPECTED_INTERVAL, N_EXPECTED)

    # 4. Store the result in a new CIN.
    body = {"m2m:cin": {"con": json.dumps(result)}}
    response = requests.post(DATA_URL+"/DataQuality/QoD_Contextual/Coverage", headers=headers(4), json=body, timeout=15)
    response.raise_for_status()
    print("coverage: "+str(result))
    return result

    
#########################################
### run tests                         ###
#########################################
def main():
    print("Create Quality of data architecture")
    Create_QoD_architecture(ORIGIN,CSE_URL,"N.SensorApp")
    print("run simulation of freshness evaluation")
    Test_Timeless(ORIGIN,CSE_URL)
    
    print("run simulation of coverage evaluation with correct coverage")
    Test_Coverage(ORIGIN,CSE_URL+"/SensorApp/Temperature",0)
    
    print("run simulation of coverage evaluation with inccorrect coverage")
    Test_Coverage(ORIGIN,CSE_URL+"/SensorApp/Temperature",1)
    
if __name__ == "__main__":
    main()
