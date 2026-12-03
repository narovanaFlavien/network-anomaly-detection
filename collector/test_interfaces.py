from src.interfaces.interface_service import (
    get_network_interface,
    InterfaceNotFoundError
)


try:
    # Recherche de l'interface Wi-Fi
    wifi = get_network_interface("Wi-Fi")

    print("Interface retrouvée !")
    print("Nom :", wifi.name)
    print("Source :", wifi.capture_source)
    print("IPv4 :", wifi.ipv4)

except InterfaceNotFoundError as error:
    print(error)