# OWASP ZAP - Secure Student Portal

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 0 |
| Medium | 1 |
| Low | 0 |
| Informational | 6 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Low | Warning |  | ZAP errors logged - see the zap.log file for details | 2    |
| Low | Warning |  | ZAP warnings logged - see the zap.log file for details | 6    |
| Info | Informational | http://127.0.0.1:5051 | Percentage of responses with status code 2xx | 44 % |
| Info | Informational | http://127.0.0.1:5051 | Percentage of responses with status code 3xx | 40 % |
| Info | Informational | http://127.0.0.1:5051 | Percentage of responses with status code 4xx | 14 % |
| Info | Informational | http://127.0.0.1:5051 | Percentage of endpoints with content type text/html | 82 % |
| Info | Informational | http://127.0.0.1:5051 | Percentage of endpoints with content type text/markdown | 6 % |
| Info | Informational | http://127.0.0.1:5051 | Percentage of endpoints with content type text/plain | 10 % |
| Info | Informational | http://127.0.0.1:5051 | Percentage of endpoints with method GET | 93 % |
| Info | Informational | http://127.0.0.1:5051 | Percentage of endpoints with method POST | 6 % |
| Info | Informational | http://127.0.0.1:5051 | Count of total endpoints | 29    |
| Info | Informational | https://127.0.0.1:5051 | Percentage of endpoints with method GET | 100 % |
| Info | Informational | https://127.0.0.1:5051 | Count of total endpoints | 1    |




## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| HTTP Only Site | Medium | 1 |
| Authentication Request Identified | Informational | 4 |
| Information Disclosure - Sensitive Information in URL | Informational | Systemic |
| Modern Web Application | Informational | 1 |
| Session Management Response Identified | Informational | 5 |
| User Agent Fuzzer | Informational | Systemic |
| User Controllable HTML Element Attribute (Potential XSS) | Informational | 22 |




## Alert Detail



### [ HTTP Only Site ](https://www.zaproxy.org/docs/alerts/10106/)



##### Medium (Medium)

### Description

The site is only served under HTTP and not HTTPS.

* URL: http://127.0.0.1:5051/lab/%3Fpayload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E
  * Node Name: `https://127.0.0.1:5051/lab/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: `Failed to connect.
ZAP attempted to connect via: https://127.0.0.1:5051/lab/`


Instances: 1

### Solution

Configure your web or application server to use SSL (https).

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html)
* [ https://letsencrypt.org/ ](https://letsencrypt.org/)


#### CWE Id: [ 311 ](https://cwe.mitre.org/data/definitions/311.html)


#### WASC Id: 4

#### Source ID: 1

### [ Authentication Request Identified ](https://www.zaproxy.org/docs/alerts/10111/)



##### Informational (Low)

### Description

The given request has been identified as an authentication request. The 'Other Info' field contains a set of key=value lines which identify any relevant fields. If the request is in a context which has an Authentication Method set to "Auto-Detect" then this rule will change the authentication to match the request identified.

* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,username,value)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=' OR '1'='1
passwordParam=password
referer=http://127.0.0.1:5051/report/files/zap-report.html`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,username,value)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=' OR '1'='1
passwordParam=password
referer=http://127.0.0.1:5051/report/files/zap-report.html`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,payload,username)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=' OR '1'='1
passwordParam=password
referer=http://127.0.0.1:5051/report/files/zap-report.html`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,username)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=' OR '1'='1
passwordParam=password
referer=http://127.0.0.1:5051/report/files/zap-report.html`


Instances: 4

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/)



#### Source ID: 3

### [ Information Disclosure - Sensitive Information in URL ](https://www.zaproxy.org/docs/alerts/10024/)



##### Informational (Medium)

### Description

The request appeared to contain sensitive information leaked in the URL. This can violate PCI and most organizational compliance policies. You can configure the list of strings for this check to add or remove values specific to your environment.

* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,username,value)`
  * Method: `GET`
  * Parameter: `password`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `The URL contains potentially sensitive information. The following string was found via the pattern: pass
password`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,username,value)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `username`
  * Other Info: `The URL contains potentially sensitive information. The following string was found via the pattern: user
username`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,payload,username)`
  * Method: `GET`
  * Parameter: `password`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `The URL contains potentially sensitive information. The following string was found via the pattern: pass
password`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,payload,username)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `username`
  * Other Info: `The URL contains potentially sensitive information. The following string was found via the pattern: user
username`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,username)`
  * Method: `GET`
  * Parameter: `password`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `The URL contains potentially sensitive information. The following string was found via the pattern: pass
password`

Instances: Systemic


### Solution

Do not pass sensitive information in URIs.

### Reference



#### CWE Id: [ 598 ](https://cwe.mitre.org/data/definitions/598.html)


#### WASC Id: 13

#### Source ID: 3

### [ Modern Web Application ](https://www.zaproxy.org/docs/alerts/10109/)



##### Informational (Medium)

### Description

The application appears to be a modern web application. If you need to explore it automatically then the Ajax Spider may well be more effective than the standard one.

* URL: http://127.0.0.1:5051/report/files/zap-report.html
  * Node Name: `http://127.0.0.1:5051/report/files/zap-report.html`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<a
						id="40018"></a>`
  * Other Info: `Links have been found that do not have traditional href attributes, which is an indication that this is a modern web application.`


Instances: 1

### Solution

This is an informational alert and so no changes are required.

### Reference




#### Source ID: 3

### [ Session Management Response Identified ](https://www.zaproxy.org/docs/alerts/10112/)



##### Informational (High)

### Description

The given response has been identified as containing a session management token. The 'Other Info' field contains a set of header tokens that can be used in the Header Based Session Management Method. If the request is in a context which has a Session Management Method set to "Auto-Detect" then this rule will change the session management to use the tokens identified.

* URL: http://127.0.0.1:5051
  * Node Name: `http://127.0.0.1:5051`
  * Method: `GET`
  * Parameter: `ssp_session`
  * Attack: ``
  * Evidence: `ssp_session`
  * Other Info: `cookie:ssp_session`
* URL: http://127.0.0.1:5051/login
  * Node Name: `http://127.0.0.1:5051/login`
  * Method: `GET`
  * Parameter: `ssp_session`
  * Attack: ``
  * Evidence: `ssp_session`
  * Other Info: `cookie:ssp_session`
* URL: http://127.0.0.1:5051/robots.txt
  * Node Name: `http://127.0.0.1:5051/robots.txt`
  * Method: `GET`
  * Parameter: `ssp_session`
  * Attack: ``
  * Evidence: `ssp_session`
  * Other Info: `cookie:ssp_session`
* URL: http://127.0.0.1:5051/login
  * Node Name: `http://127.0.0.1:5051/login ()(csrf_token,identifier,password)`
  * Method: `POST`
  * Parameter: `ssp_session`
  * Attack: ``
  * Evidence: `ssp_session`
  * Other Info: `cookie:ssp_session`
* URL: http://127.0.0.1:5051/login
  * Node Name: `http://127.0.0.1:5051/login ()(csrf_token,identifier,password)`
  * Method: `POST`
  * Parameter: `ssp_session`
  * Attack: ``
  * Evidence: `ssp_session`
  * Other Info: `cookie:ssp_session`


Instances: 5

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/)



#### Source ID: 3

### [ User Agent Fuzzer ](https://www.zaproxy.org/docs/alerts/10104/)



##### Informational (Medium)

### Description

Check for differences in response based on fuzzed User Agent (eg. mobile sites, access as a Search Engine Crawler). Compares the response statuscode and the hashcode of the response body with the original response.

* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,username)`
  * Method: `GET`
  * Parameter: `Header User-Agent`
  * Attack: `Mozilla/4.0 (compatible; MSIE 8.0; Windows NT 6.1)`
  * Evidence: ``
  * Other Info: ``
* URL: http://127.0.0.1:5051/lab/%3Fpayload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E
  * Node Name: `http://127.0.0.1:5051/lab/ (payload)`
  * Method: `GET`
  * Parameter: `Header User-Agent`
  * Attack: `Mozilla/4.0 (compatible; MSIE 7.0; Windows NT 6.0)`
  * Evidence: ``
  * Other Info: ``
* URL: http://127.0.0.1:5051/lab/%3Fpayload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E
  * Node Name: `http://127.0.0.1:5051/lab/ (payload)`
  * Method: `GET`
  * Parameter: `Header User-Agent`
  * Attack: `Mozilla/4.0 (compatible; MSIE 8.0; Windows NT 6.1)`
  * Evidence: ``
  * Other Info: ``

Instances: Systemic


### Solution



### Reference


* [ https://owasp.org/wstg ](https://owasp.org/wstg)



#### Source ID: 1

### [ User Controllable HTML Element Attribute (Potential XSS) ](https://www.zaproxy.org/docs/alerts/10031/)



##### Informational (Low)

### Description

This check looks at user-supplied input in query string parameters and POST data to identify where certain HTML attribute values might be controlled. This provides hot-spot detection for XSS (cross-site scripting) that will require further review by a security analyst to determine exploitability.

* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,username,value)`
  * Method: `GET`
  * Parameter: `field`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&username=%27+OR+%271%27%3D%271&value=21CSE00123

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
field=roll_number

The user-controlled value was:
roll_number`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,username,value)`
  * Method: `GET`
  * Parameter: `payload`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&username=%27+OR+%271%27%3D%271&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
payload=<script>alert(document.cookie)</script>

The user-controlled value was:
<script>alert(document.cookie)</script>`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,username,value)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&username=%27+OR+%271%27%3D%271&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
username=' OR '1'='1

The user-controlled value was:
' or '1'='1`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,username,value)`
  * Method: `GET`
  * Parameter: `value`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&username=%27+OR+%271%27%3D%271&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
value=21CSE00123

The user-controlled value was:
21cse00123`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,value)`
  * Method: `GET`
  * Parameter: `field`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&value=21CSE00123

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
field=roll_number

The user-controlled value was:
roll_number`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,value)`
  * Method: `GET`
  * Parameter: `payload`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
payload=<script>alert(document.cookie)</script>

The user-controlled value was:
<script>alert(document.cookie)</script>`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,payload,value)`
  * Method: `GET`
  * Parameter: `value`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
value=21CSE00123

The user-controlled value was:
21cse00123`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,username,value)`
  * Method: `GET`
  * Parameter: `field`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&username=%27+OR+%271%27%3D%271&value=21CSE00123

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
field=roll_number

The user-controlled value was:
roll_number`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,username,value)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&username=%27+OR+%271%27%3D%271&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
username=' OR '1'='1

The user-controlled value was:
' or '1'='1`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&username=%2527+OR+%25271%2527%253D%25271&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,username,value)`
  * Method: `GET`
  * Parameter: `value`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&username=%27+OR+%271%27%3D%271&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
value=21CSE00123

The user-controlled value was:
21cse00123`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,value)`
  * Method: `GET`
  * Parameter: `field`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&value=21CSE00123

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
field=roll_number

The user-controlled value was:
roll_number`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&password=ZAP&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,password,value)`
  * Method: `GET`
  * Parameter: `value`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&password=ZAP&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
value=21CSE00123

The user-controlled value was:
21cse00123`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,payload,value)`
  * Method: `GET`
  * Parameter: `field`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&value=21CSE00123

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
field=roll_number

The user-controlled value was:
roll_number`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,payload,value)`
  * Method: `GET`
  * Parameter: `payload`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
payload=<script>alert(document.cookie)</script>

The user-controlled value was:
<script>alert(document.cookie)</script>`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,payload,value)`
  * Method: `GET`
  * Parameter: `value`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
value=21CSE00123

The user-controlled value was:
21cse00123`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,value)`
  * Method: `GET`
  * Parameter: `field`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number&value=21CSE00123

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
field=roll_number

The user-controlled value was:
roll_number`
* URL: http://127.0.0.1:5051/lab/%3Ffield=roll_number+AND+1%253D1+--+&value=21CSE00123
  * Node Name: `http://127.0.0.1:5051/lab/ (field,value)`
  * Method: `GET`
  * Parameter: `value`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?field=roll_number+AND+1%3D1+--+&value=21CSE00123

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
value=21CSE00123

The user-controlled value was:
21cse00123`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E
  * Node Name: `http://127.0.0.1:5051/lab/ (password,payload)`
  * Method: `GET`
  * Parameter: `payload`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
payload=<script>alert(document.cookie)</script>

The user-controlled value was:
<script>alert(document.cookie)</script>`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,payload,username)`
  * Method: `GET`
  * Parameter: `payload`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&username=%27+OR+%271%27%3D%271

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
payload=<script>alert(document.cookie)</script>

The user-controlled value was:
<script>alert(document.cookie)</script>`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&payload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,payload,username)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?password=ZAP&payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E&username=%27+OR+%271%27%3D%271

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
username=' OR '1'='1

The user-controlled value was:
' or '1'='1`
* URL: http://127.0.0.1:5051/lab/%3Fpassword=ZAP&username=%2527+OR+%25271%2527%253D%25271
  * Node Name: `http://127.0.0.1:5051/lab/ (password,username)`
  * Method: `GET`
  * Parameter: `username`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?password=ZAP&username=%27+OR+%271%27%3D%271

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
username=' OR '1'='1

The user-controlled value was:
' or '1'='1`
* URL: http://127.0.0.1:5051/lab/%3Fpayload=%253Cscript%253Ealert%2528document.cookie%2529%253C%252Fscript%253E
  * Node Name: `http://127.0.0.1:5051/lab/ (payload)`
  * Method: `GET`
  * Parameter: `payload`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://127.0.0.1:5051/lab/?payload=%3Cscript%3Ealert%28document.cookie%29%3C%2Fscript%3E

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
payload=<script>alert(document.cookie)</script>

The user-controlled value was:
<script>alert(document.cookie)</script>`


Instances: 22

### Solution

Validate all input and sanitize output it before writing to any HTML attributes.

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)


#### CWE Id: [ 20 ](https://cwe.mitre.org/data/definitions/20.html)


#### WASC Id: 20

#### Source ID: 3


