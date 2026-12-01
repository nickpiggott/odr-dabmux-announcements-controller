#!/usr/bin/python3
import socket, os
from urllib.parse import urlparse
from urllib.parse import parse_qs

try:
  import RPi.GPIO as GPIO
  GPIO_PRESENT = True
except:
  GPIO_PRESENT = False


def main():
  # multiplexes is an array of multiplexes in the format (IP address as a string, port as an integer)
  # multiplexers = [("10.8.0.20",12721),("10.8.0.24",12721),("10.8.0.31",12721)]
  multiplexers = [("10.8.0.1",12721)]
  service = "radiowomad_traffic"
  ta_delay = 12000
  if GPIO_PRESENT:
    rds_ta_pin = 11
    GPIO.setmode(GPIO.BOARD)
    GPIO.setup(rds_ta_pin, GPIO.OUT)

  try:
    url = os.environ["REQUEST_URI"] 
    arguments = parse_qs(urlparse(url).query)
  except:
    arguments = []

  if "ta" not in arguments:
    print("Status: 400 Bad Request")
    print("Access-Control-Allow-Origin: *")
    print("Content-Type: text/html")
    print("")
    print("<head><title>Announcement Management</title></head>")
    print("<body><h1>Announcement Management</h1><h2>Bad Request</h2>")
    print("<p>You must supply the parameter: <pre>ta</pre> with a value of: <pre>on|off</pre></p>")
    print(arguments)
    print("</body>")
    return

  flag = arguments["ta"][0]

  if (flag != "on" and flag != "off"):
    print ("Status: 400 Bad Request")
    print ("Access-Control-Allow-Origin: *")
    print ("Content-Type: text/html")
    print ("")
    print ("<head><title>Announcement Management</title></head>")
    print ("<body><h1>Announcement Management</h1><h2>Bad Request</h2>")
    print ("<p>You must supply the parameter: <pre>ta</pre> with a value of: <pre>on|off</pre></p>")
    print(arguments)
    print ("</body>")
    return

  header = '<head><title>Announcement Management</title></head>'
  header += '<body><h1>Announcement Management</h1>'
  header += '<h2>Setting State to: ' + flag.title() + '</h2>'
  status = '<hr/><h3>DAB Multiplexes</h3>'

  failure = False
  flag = int(flag == "on")

# ok, let's first connect to the muxes and set the values

  for multiplexer in multiplexers:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2)
    status += '<p>Multiplexer: ' + multiplexer[0] + ':' + str(multiplexer[1]) + ', Response: '

    try:
      s.connect(multiplexer)
    except socket.error as e:
      failure = True
      status += 'Error opening connection: ' + str(e) + ' </p> '
      continue

    response = ''
    try :
      while response[-2:] != "> ":
        response = s.recv(1024).decode("utf-8")

    except socket.error as e:
      failure = True
      status += 'Error opening connection: ' + str(e) + ' '

    if flag == 1:
      action = "start_in"
    else:
      action = "stop_in"

    try: 
      s.send(('set ' + service + ' '  + action + ' ' + str(ta_delay) + '\n').encode()) 
    except socket.error as e:
      failure = True
      status += 'Error opening connection: ' + str(e) + ' '

    try:
      response = s.recv(1024).decode("utf-8")
      if response[:2] != "ok":
        failure = True
      status += response 
    except socket.error as e:
      failure = True
      status += 'Error opening connection: ' + str(e) + ' '

    try: 
      s.send(('exit\n').encode()) 
    except socket.error as e:
      failure = True
      status += 'Error opening connection: ' + str(e) + ' '

    status += "</p>"
    s.shutdown(socket.SHUT_RDWR)
    s.close()

# now let's set the GPIO pin

  if GPIO_PRESENT:    
    GPIO.output(rds_ta_pin, flag)
    status += '<hr/><h3>FM RDS Encoder</h3><p>RDS TA Flag on GPIO PIN ' + str(rds_ta_pin) + ' state: ' + str(GPIO.input(rds_ta_pin)) + '</p>'
    status += '</body>'

  if failure:
    print ("Status: 422 Unprocessable Content")
    status = header + '<h2>Traffic Announcement Update Failures</h2>' + status
  else:
    print ("Status: 200 OK")
    status = header + '<h2>Traffic Announcements Successfully Updated</h2>' + status
  print ("Access-Control-Allow-Origin: *")
  print ("Content-Type: text/html")
  print ("")
  print (status)


main()


