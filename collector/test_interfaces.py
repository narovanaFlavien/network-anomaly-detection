from scapy.all import get_if_list, get_if_addr, get_if_hwaddr

interfaces = get_if_list()

print("Interfaces réseau détectées :")
print("-" * 50)

for interface in interfaces:
    try:
        ip = get_if_addr(interface)
        mac = get_if_hwaddr(interface)

        print(f"Interface : {interface}")
        print(f"IP        : {ip}")
        print(f"MAC       : {mac}")
        print("-" * 50)

    except Exception as error:
        print(f"Erreur sur {interface}: {error}")