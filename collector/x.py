
import csv
import os
from datetime import datetime

import psutil
from nfstream import NFStreamer
from scapy.arch.windows import get_windows_if_list


# =====================================================
# CONFIGURATION
# =====================================================

IDLE_TIMEOUT = 5       # Expiration après 5 secondes d'inactivité
ACTIVE_TIMEOUT = 60    # Expiration après 60 secondes maximum
OUTPUT_DIR = "captures"



FEATURES = [
    # Identification
    "id",
    "expiration_id",

    # Informations réseau
    "src_ip",
    "src_mac",
    "src_oui",
    "src_port",
    "dst_ip",
    "dst_mac",
    "dst_oui",
    "dst_port",
    "protocol",
    "ip_version",
    "vlan_id",
    "tunnel_id",

    # Informations temporelles bidirectionnelles
    "bidirectional_first_seen_ms",
    "bidirectional_last_seen_ms",
    "bidirectional_duration_ms",

    # Statistiques temporelles source -> destination
    "src2dst_first_seen_ms",
    "src2dst_last_seen_ms",
    "src2dst_duration_ms",

    # Statistiques temporelles destination -> source
    "dst2src_first_seen_ms",
    "dst2src_last_seen_ms",
    "dst2src_duration_ms",

    # Nombre de paquets et octets
    "bidirectional_packets",
    "bidirectional_bytes",
    "src2dst_packets",
    "src2dst_bytes",
    "dst2src_packets",
    "dst2src_bytes",

    # Taille des paquets bidirectionnels
    "bidirectional_min_ps",
    "bidirectional_mean_ps",
    "bidirectional_stddev_ps",
    "bidirectional_max_ps",

    # Taille des paquets source -> destination
    "src2dst_min_ps",
    "src2dst_mean_ps",
    "src2dst_stddev_ps",
    "src2dst_max_ps",

    # Taille des paquets destination -> source
    "dst2src_min_ps",
    "dst2src_mean_ps",
    "dst2src_stddev_ps",
    "dst2src_max_ps",

    # Intervalles entre paquets bidirectionnels
    "bidirectional_min_piat_ms",
    "bidirectional_mean_piat_ms",
    "bidirectional_stddev_piat_ms",
    "bidirectional_max_piat_ms",

    # Intervalles source -> destination
    "src2dst_min_piat_ms",
    "src2dst_mean_piat_ms",
    "src2dst_stddev_piat_ms",
    "src2dst_max_piat_ms",

    # Intervalles destination -> source
    "dst2src_min_piat_ms",
    "dst2src_mean_piat_ms",
    "dst2src_stddev_piat_ms",
    "dst2src_max_piat_ms",

    # Drapeaux TCP bidirectionnels
    "bidirectional_syn_packets",
    "bidirectional_cwr_packets",
    "bidirectional_ece_packets",
    "bidirectional_urg_packets",
    "bidirectional_ack_packets",
    "bidirectional_psh_packets",
    "bidirectional_rst_packets",
    "bidirectional_fin_packets",

    # Drapeaux TCP source -> destination
    "src2dst_syn_packets",
    "src2dst_cwr_packets",
    "src2dst_ece_packets",
    "src2dst_urg_packets",
    "src2dst_ack_packets",
    "src2dst_psh_packets",
    "src2dst_rst_packets",
    "src2dst_fin_packets",

    # Drapeaux TCP destination -> source
    "dst2src_syn_packets",
    "dst2src_cwr_packets",
    "dst2src_ece_packets",
    "dst2src_urg_packets",
    "dst2src_ack_packets",
    "dst2src_psh_packets",
    "dst2src_rst_packets",
    "dst2src_fin_packets",

    # Identification applicative
    "application_name",
    "application_category_name",
    "application_is_guessed",
    "application_confidence",
    "requested_server_name",

    # Empreintes et informations applicatives
    "client_fingerprint",
    "server_fingerprint",
    "user_agent",
    "content_type",
]



# =====================================================
# 1. AFFICHER LES INTERFACES RESEAU
# =====================================================

def get_interfaces():
    """
    Récupère les interfaces Windows et construit
    leurs noms de périphériques Npcap.
    """

    interfaces = []

    try:
        windows_interfaces = get_windows_if_list()

        for interface in windows_interfaces:

            name = interface.get("name")
            guid = interface.get("guid")

            if not name or not guid:
                continue

            # Construction du nom attendu par Npcap
            npcap_name = rf"\Device\NPF_{guid}"

            interfaces.append({
                "name": name,
                "guid": guid,
                "npcap_name": npcap_name,
                "ips": interface.get("ips", [])
            })

        return interfaces

    except Exception as error:
        print(f"Erreur de récupération des interfaces : {error}")
        return []



def select_interface():
    interfaces = get_interfaces()

    if not interfaces:
        print("Aucune interface réseau détectée.")
        return None

    print("\n========== INTERFACES RESEAU ==========")

    for index, interface in enumerate(interfaces, start=1):

        print(f"\n[{index}] {interface['name']}")
        print(f"    GUID : {interface['guid']}")
        print(f"    Npcap : {interface['npcap_name']}")

        if interface["ips"]:
            print(f"    IP : {', '.join(interface['ips'])}")

    print("\n[0] Quitter")

    while True:
        try:
            choice = int(input("\nChoisissez une interface : "))

            if choice == 0:
                return None

            if 1 <= choice <= len(interfaces):

                selected = interfaces[choice - 1]

                print("\nInterface sélectionnée :")
                print(f"Nom Windows : {selected['name']}")
                print(f"Nom Npcap : {selected['npcap_name']}")

                # Retourner le nom Npcap, pas le nom Windows
                return selected["npcap_name"]

            print("Choix invalide.")

        except ValueError:
            print("Veuillez entrer un nombre valide.")


# =====================================================
# 2. PREPARER LE FICHIER CSV
# =====================================================

def create_csv():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    filename = f"flows_{timestamp}.csv"
    filepath = os.path.join(OUTPUT_DIR, filename)

    return filepath


# =====================================================
# 3. CAPTURE ET EXTRACTION DES FLOWS
# =====================================================

def capture_flows(interface):

    filepath = create_csv()

    print("\n========== CAPTURE EN COURS ==========")
    print(f"Interface : {interface}")
    print(f"Fichier   : {filepath}")
    print("Appuyez sur CTRL + C pour arrêter.\n")

    flow_count = 0

    try:
        # Initialisation de NFStream
        streamer = NFStreamer(
            source=interface,

            # Analyse des caractéristiques statistiques
            statistical_analysis=True,

            # Analyse applicative
            n_dissections=20,

            # Expiration des flows
            idle_timeout=IDLE_TIMEOUT,
            active_timeout=ACTIVE_TIMEOUT,

            # Comptabilisation des octets au niveau IP
            accounting_mode=1,

            # Capture en mode promiscuous
            promiscuous_mode=True,

            snapshot_length=1536,
        )

        # Ouverture du CSV en mode ajout
        with open(
            filepath,
            mode="w",
            newline="",
            encoding="utf-8-sig"
        ) as csvfile:

            writer = csv.DictWriter(
                csvfile,
                fieldnames=FEATURES,
                extrasaction="ignore"
            )

            writer.writeheader()
            csvfile.flush()

            # Lecture continue des flows
            for flow in streamer:

                # Extraction des caractéristiques
                row = {
                    feature: getattr(flow, feature, None)
                    for feature in FEATURES
                }

                # Enregistrement dans le CSV
                writer.writerow(row)

                # Sauvegarde immédiate
                csvfile.flush()

                flow_count += 1

                print(
                    f"[FLOW {flow_count}] "
                    f"{flow.src_ip}:{flow.src_port} -> "
                    f"{flow.dst_ip}:{flow.dst_port} | "
                    f"Protocol: {flow.protocol} | "
                    f"Packets: {flow.bidirectional_packets} | "
                    f"Bytes: {flow.bidirectional_bytes}"
                )

    except KeyboardInterrupt:
        print("\n\nCapture interrompue par l'utilisateur.")

    except Exception as error:
        print(f"\nErreur pendant la capture : {error}")

    finally:
        print("\n========== RESULTAT ==========")
        print(f"Nombre de flows : {flow_count}")
        print(f"Fichier CSV     : {filepath}")


# =====================================================
# 4. PROGRAMME PRINCIPAL
# =====================================================

def main():

    print("======================================")
    print("       NFSTREAM - FLOW CAPTURE")
    print("======================================")

    interface = select_interface()

    if interface is None:
        print("Programme terminé.")
        return

    capture_flows(interface)


if __name__ == "__main__":
    main()
