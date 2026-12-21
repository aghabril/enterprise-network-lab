import platform
import subprocess
import ipaddress

#define ansi color codes
GREEN = "\033[92m"
RED = "\033[91m"
RESET = "\033[0m"

#simple pinging function sends 3 pings, 10s timeout
def ping_ip(ip_address):
    # Windows uses '-n', while Linux and macOS use '-c'
    param = "-n" if platform.system().lower() == "windows" else "-c"
    command = ["ping", param, "3", ip_address]

    # Run the ping command and hide the terminal output
    try: 
        result = subprocess.run( command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout = 10)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
        
#test to see if it's a valid ipv4 address
def is_valid_ipv4(address):
    try:
        ipaddress.IPv4Address(address)
        return True
    except ValueError:
        return False
#dns query that results the ip address, or addresses for a given domain name, 5s timeout
def dns_query(dns_server, address):
    try:
        result = subprocess.run(
            ["dig", f"@{dns_server}", address, "A", "+short"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode != 0:
            return ""
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return ""


#targets and expected test results for reachability
targets = {
    "Engineering gateway": "10.10.0.1",
    "Engineering host": "10.10.0.6",
    "Sales gateway": "10.10.0.129",
    "Sales host": "10.10.0.134",
    "Administration gateway": "10.10.0.161",
    "Administration host": "10.10.0.166",
    "Servers gateway": "10.10.0.193",
    "SRV1": "10.10.0.194",
    "SRV2": "10.10.0.195",
    "IT gateway": "10.10.0.209",
    "IT host": "10.10.0.214",
    "Guest gateway": "10.10.0.65",
    "Guest host": "10.10.0.66",
    "Google": "google.com",
    "External IP": "8.8.8.8"
    }

expected = {
    #Sales VLAN
    101: {
        "Engineering gateway": False,
        "Engineering host": False,
        "Sales gateway": True,
        "Sales host": True,
        "Administration gateway": False,
        "Administration host": False,
        "Servers gateway": False,
        "SRV1": False,
        "SRV2": False,
        "IT gateway": False,
        "IT host": False,
        "Guest gateway": False,
        "Guest host": False,
        "Google": True,
        "External IP": True
    },
    #Engineering VLAN
    102: {
        "Engineering gateway": True,
        "Engineering host": True,
        "Sales gateway": False,
        "Sales host": False,
        "Administration gateway": False,
        "Administration host": False,
        "Servers gateway": False,
        "SRV1": False,
        "SRV2": False,
        "IT gateway": False,
        "IT host": False,
        "Guest gateway": False,
        "Guest host": False,
        "Google": True,
        "External IP": True
    },
    #Administration VLAN
    103: {
        "Engineering gateway": False,
        "Engineering host": False,
        "Sales gateway": False,
        "Sales host": False,
        "Administration gateway": True,
        "Administration host": True,
        "Servers gateway": False,
        "SRV1": False,
        "SRV2": False,
        "IT gateway": False,
        "IT host": False,
        "Guest gateway": False,
        "Guest host": False,
        "Google": True,
        "External IP": True
    },
    #Servers VLAN
    110: {
        "Engineering gateway": False,
        "Engineering host": False,
        "Sales gateway": False,
        "Sales host": False,
        "Administration gateway": False,
        "Administration host": False,
        "Servers gateway": True,
        "SRV1": True,
        "SRV2": True,
        "IT gateway": False,
        "IT host": False,
        "Guest gateway": False,
        "Guest host": False,
        "Google": False,
        "External IP": False
    },
    #IT/Management VLAN
    120: {
        "Engineering gateway": True,
        "Engineering host": True,
        "Sales gateway": True,
        "Sales host": True,
        "Administration gateway": True,
        "Administration host": True,
        "Servers gateway": True,
        "SRV1": True,
        "SRV2": True,
        "IT gateway": True,
        "IT host": True,
        "Guest gateway": True,
        "Guest host": True,
        "Google": True,
        "External IP": True
    },
    #Guest VLAN
    130: {
        "Engineering gateway": False,
        "Engineering host": False,
        "Sales gateway": False,
        "Sales host": False,
        "Administration gateway": False,
        "Administration host": False,
        "Servers gateway": False,
        "SRV1": False,
        "SRV2": False,
        "IT gateway": False,
        "IT host": False,
        "Guest gateway": True,
        "Guest host": True,
        "Google": True,
        "External IP": True
    }

}


#all of the tests to run {dns server: target address}
dns_test = {
    "Verify internal records": ( "10.10.0.194", "srv2.campus.test", "10.10.0.195" ), 
    "Verify external resolution through SRV1": ("10.10.0.194", "google.com", None ),
    "Verify direct access to public DNS": ("8.8.8.8", "google.com", None )
    }
    
#expected results of the tests
expected_dns = {
    101: {
        "Verify internal records": True,
        "Verify external resolution through SRV1": True,
        "Verify direct access to public DNS": True
        },
    102: {
        "Verify internal records": True,
        "Verify external resolution through SRV1": True,
        "Verify direct access to public DNS": True
        },
    103: {
        "Verify internal records": True,
        "Verify external resolution through SRV1": True,
        "Verify direct access to public DNS": True
        },
    110: {
        "Verify internal records": True,
        "Verify external resolution through SRV1": True,
        "Verify direct access to public DNS": False
        },
    120: {
        "Verify internal records": True,
        "Verify external resolution through SRV1": True,
        "Verify direct access to public DNS": True
        },
    130: {
        "Verify internal records": False,
        "Verify external resolution through SRV1": False,
        "Verify direct access to public DNS": True
        }
    }

    

#Enter the VLAN to test 
print ("Valid VLANs")
for name in expected:
    print(f"VLAN {name}")
while True:
    vlan = int (input("Enter the VLAN to test: "))
    if vlan not in expected:
        print (f"{vlan} is not a valid VLAN")
    else:
        break;
    
#perform reachability tests        
reachability_pass_total = 0
for name, ip in targets.items():
    print(f"Pinging {name}")
    print(f"Expected result: {'Reachable' if expected[vlan][name] else 'Unreachable'} " )
    ping_result = ping_ip(ip)
    if ping_result:
        print(f"{ip} is Reachable.")
    else:
        print(f"{ip} is Unreachable.")
    print(f"Result: {GREEN + 'Pass' if ping_result == expected[vlan][name] else RED + 'Failed'}{RESET}\n")
        #count the number of passed tests
    if ping_result == expected[vlan][name]:
        reachability_pass_total += 1
        


dns_pass_total = 0
for test, (dns_server, target_address, resolved_ip) in dns_test.items():
    answer = dns_query(dns_server, target_address)

    valid_ip = any(is_valid_ipv4(line) for line in answer.splitlines())
    passed = valid_ip == expected_dns[vlan][test]

    if passed and valid_ip and resolved_ip is not None:
        passed = answer == resolved_ip

    print(test)
    print(f"Expected result: {'Address resolved' if expected_dns[vlan][test] else 'Address not resolved'}")
    print(f"Result: {'Address resolved' if valid_ip else 'Address not resolved'}")
    print(f"DNS response: {answer or 'No answer'}")

    if passed:
        dns_pass_total += 1

    print(f"Test: {GREEN + 'Passed' if passed else RED + 'Failed'}{RESET}\n")


print("\nAttempting SFTP connection to SRV2")
print("If connected, verify file access and enter 'exit' when finished.")
subprocess.run(["sftp", "-o", "ConnectTimeout=5", "engineering@srv2.campus.test"])

print("\nAttempting Samba connection to SRV1")
print("If connected, verify share access and enter 'exit' when finished.")
subprocess.run(["smbclient", "//10.10.0.194/shared", "-U", "campususer", "-t", "5"])

print("\nAttempting to access http server http://10.10.0.195")
subprocess.run(["curl", "--max-time", "5", "http://10.10.0.195"])



#print the results for the reachability tests
reachability_total_tests = len(targets)
print (f"VLAN {vlan}")
print (f"Reachability tests: {reachability_total_tests}" )
print (f"Passed: {reachability_pass_total}")
print (f"Failed: {reachability_total_tests - reachability_pass_total}\n")


#print the results for dns tests
dns_total_tests = len(dns_test)
print(f"Total DNS tests: {dns_total_tests}")
print(f"Tests passed: {dns_pass_total}")
print(f"Tests failed: {dns_total_tests - dns_pass_total}\n")