import logging

from dataclasses import dataclass
from typing import Optional

from scapy.all import conf


logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class InterfaceNotFoundError(Exception):
    """Interface réseau introuvable."""


class AmbiguousInterfaceError(Exception):
    """Plusieurs interfaces correspondent à l'identifiant fourni."""


# ============================================================
# Modèle de données
# ============================================================

@dataclass(frozen=True)
class NetworkInterface:
    """
    Représente une interface réseau découverte par Scapy.
    """

    name: str
    description: str

    capture_source: str

    ipv4: Optional[str]
    ipv6: tuple[str, ...]

    mac: Optional[str]

    index: Optional[int]

    scapy_valid: bool


# ============================================================
# Fonctions internes
# ============================================================

def _get_ipv6_addresses(interface) -> tuple[str, ...]:
    """Récupère les adresses IPv6 d'une interface."""

    addresses = getattr(interface, "ips", {})

    if not isinstance(addresses, dict):
        return ()

    ipv6_addresses = addresses.get(6, [])

    return tuple(
        str(address)
        for address in ipv6_addresses
        if address
    )


def _convert_interface(interface) -> NetworkInterface:
    """
    Convertit une interface Scapy en NetworkInterface.
    """

    name = str(interface.name)

    # Identifiant technique utilisé par le périphérique réseau.
    # Sous Windows, il peut correspondre au chemin Npcap.
    capture_source = str(
        getattr(interface, "network_name", None) or name
    )

    description = str(
        getattr(interface, "description", None) or name
    )

    ipv4 = getattr(interface, "ip", None) or None

    mac = getattr(interface, "mac", None) or None

    index = getattr(interface, "index", None)

    # Vérifie la validité de l'interface selon Scapy.
    is_valid_method = getattr(interface, "is_valid", None)

    scapy_valid = (
        bool(is_valid_method())
        if callable(is_valid_method)
        else True
    )

    return NetworkInterface(
        name=name,
        description=description,
        capture_source=capture_source,
        ipv4=str(ipv4) if ipv4 else None,
        ipv6=_get_ipv6_addresses(interface),
        mac=str(mac) if mac else None,
        index=int(index) if index is not None else None,
        scapy_valid=scapy_valid
    )


# ============================================================
# Découverte des interfaces
# ============================================================

def get_network_interfaces() -> list[NetworkInterface]:
    """
    Retourne toutes les interfaces réseau connues par Scapy.
    """

    try:
        interfaces = [
            _convert_interface(interface)
            for interface in conf.ifaces.values()
        ]

        logger.info(
            "%d interface(s) réseau découverte(s).",
            len(interfaces)
        )

        return interfaces

    except Exception:
        logger.exception(
            "Erreur pendant la découverte des interfaces réseau."
        )

        raise


# ============================================================
# Recherche d'une interface
# ============================================================

def get_network_interface(
    identifier: str | int
) -> NetworkInterface:
    """
    Recherche une interface à partir de :

    - son nom (ex: Wi-Fi)
    - son capture_source
    - son index (ex: 27)
    """

    interfaces = get_network_interfaces()

    if isinstance(identifier, int):
        matches = [
            interface
            for interface in interfaces
            if interface.index == identifier
        ]

    else:
        matches = [
            interface
            for interface in interfaces
            if (
                interface.name == identifier
                or interface.capture_source == identifier
            )
        ]

    if not matches:
        raise InterfaceNotFoundError(
            f"Aucune interface trouvée pour : {identifier}"
        )

    if len(matches) > 1:
        raise AmbiguousInterfaceError(
            f"Plusieurs interfaces correspondent à : {identifier}"
        )

    return matches[0]


# ============================================================
# Affichage des interfaces
# ============================================================

def display_network_interfaces() -> None:
    """
    Affiche les interfaces réseau dans la console.
    """

    interfaces = get_network_interfaces()

    print("\n========== INTERFACES RÉSEAU ==========\n")

    for number, interface in enumerate(interfaces, start=1):

        print(f"Interface #{number}")

        print(f"  Nom              : {interface.name}")

        print(f"  Description      : {interface.description}")

        print(f"  Capture source   : {interface.capture_source}")

        print(f"  IPv4             : {interface.ipv4 or 'Aucune'}")

        print(
            f"  IPv6             : "
            f"{', '.join(interface.ipv6) or 'Aucune'}"
        )

        print(f"  MAC              : {interface.mac or 'Aucune'}")

        print(f"  Index            : {interface.index}")

        print(f"  Scapy valide     : {interface.scapy_valid}")

        print("---------------------------------------")


# ============================================================
# Exécution directe du module
# ============================================================

if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    display_network_interfaces()
