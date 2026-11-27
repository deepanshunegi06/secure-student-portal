# OWASP ZAP - Secure Student Portal

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 0 |
| Medium | 1 |
| Low | 0 |
| Informational | 2 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Low | Warning |  | ZAP errors logged - see the zap.log file for details | 2    |
| Low | Warning |  | ZAP warnings logged - see the zap.log file for details | 4    |
| Info | Informational | http://127.0.0.1:5050 | Percentage of responses with status code 2xx | 22 % |
| Info | Informational | http://127.0.0.1:5050 | Percentage of responses with status code 3xx | 56 % |
| Info | Informational | http://127.0.0.1:5050 | Percentage of responses with status code 4xx | 21 % |
| Info | Informational | http://127.0.0.1:5050 | Percentage of endpoints with content type text/html | 100 % |
| Info | Informational | http://127.0.0.1:5050 | Percentage of endpoints with method GET | 71 % |
| Info | Informational | http://127.0.0.1:5050 | Percentage of endpoints with method POST | 28 % |
| Info | Informational | http://127.0.0.1:5050 | Count of total endpoints | 7    |
| Info | Informational | https://127.0.0.1:5050 | Percentage of endpoints with method GET | 100 % |
| Info | Informational | https://127.0.0.1:5050 | Count of total endpoints | 1    |




## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| HTTP Only Site | Medium | 1 |
| Session Management Response Identified | Informational | 3 |
| User Agent Fuzzer | Informational | Systemic |




## Alert Detail



### [ HTTP Only Site ](https://www.zaproxy.org/docs/alerts/10106/)



##### Medium (Medium)

### Description

The site is only served under HTTP and not HTTPS.

* URL: http://127.0.0.1:5050/
  * Node Name: `https://127.0.0.1:5050/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: `Failed to connect.
ZAP attempted to connect via: https://127.0.0.1:5050/`


Instances: 1

### Solution

Configure your web or application server to use SSL (https).

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html)
* [ https://letsencrypt.org/ ](https://letsencrypt.org/)


#### CWE Id: [ 311 ](https://cwe.mitre.org/data/definitions/311.html)


#### WASC Id: 4

#### Source ID: 1

### [ Session Management Response Identified ](https://www.zaproxy.org/docs/alerts/10112/)



##### Informational (Medium)

### Description

The given response has been identified as containing a session management token. The 'Other Info' field contains a set of header tokens that can be used in the Header Based Session Management Method. If the request is in a context which has a Session Management Method set to "Auto-Detect" then this rule will change the session management to use the tokens identified.

* URL: http://127.0.0.1:5050/login
  * Node Name: `http://127.0.0.1:5050/login`
  * Method: `GET`
  * Parameter: `ssp_session`
  * Attack: ``
  * Evidence: `ssp_session`
  * Other Info: `cookie:ssp_session`
* URL: http://127.0.0.1:5050/login
  * Node Name: `http://127.0.0.1:5050/login ()(csrf_token,identifier,password)`
  * Method: `POST`
  * Parameter: `ssp_session`
  * Attack: ``
  * Evidence: `ssp_session`
  * Other Info: `cookie:ssp_session`
* URL: http://127.0.0.1:5050/login
  * Node Name: `http://127.0.0.1:5050/login ()(csrf_token,identifier,password)`
  * Method: `POST`
  * Parameter: `ssp_session`
  * Attack: ``
  * Evidence: `ssp_session`
  * Other Info: `cookie:ssp_session`


Instances: 3

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/)



#### Source ID: 3

### [ User Agent Fuzzer ](https://www.zaproxy.org/docs/alerts/10104/)



##### Informational (Medium)

### Description

Check for differences in response based on fuzzed User Agent (eg. mobile sites, access as a Search Engine Crawler). Compares the response statuscode and the hashcode of the response body with the original response.

* URL: http://127.0.0.1:5050/login
  * Node Name: `http://127.0.0.1:5050/login ()(csrf_token,identifier,password)`
  * Method: `POST`
  * Parameter: `Header User-Agent`
  * Attack: `Mozilla/4.0 (compatible; MSIE 6.0; Windows NT 5.1)`
  * Evidence: ``
  * Other Info: ``
* URL: http://127.0.0.1:5050/login
  * Node Name: `http://127.0.0.1:5050/login ()(csrf_token,identifier,password)`
  * Method: `POST`
  * Parameter: `Header User-Agent`
  * Attack: `Mozilla/4.0 (compatible; MSIE 7.0; Windows NT 6.0)`
  * Evidence: ``
  * Other Info: ``
* URL: http://127.0.0.1:5050/login
  * Node Name: `http://127.0.0.1:5050/login ()(csrf_token,identifier,password)`
  * Method: `POST`
  * Parameter: `Header User-Agent`
  * Attack: `Mozilla/4.0 (compatible; MSIE 8.0; Windows NT 6.1)`
  * Evidence: ``
  * Other Info: ``

Instances: Systemic


### Solution



### Reference


* [ https://owasp.org/wstg ](https://owasp.org/wstg)



#### Source ID: 1


