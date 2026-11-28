from nfstream import NFStreamer

# Remplacer par le nom exact de l'interface
# identifié pendant le test Scapy.
INTERFACE = r"\Device\NPF_{EDEED54E-4206-4C3B-903F-7C7EFB3628AC}"

def main():
    print(f"Démarrage de la capture sur : {INTERFACE}")

    streamer = NFStreamer(
        source=INTERFACE,
        idle_timeout=3,
        active_timeout=10,
        statistical_analysis=True,
        max_nflows=5,
        n_dissections=20,

                # Comptabilisation des octets au niveau IP
                accounting_mode=1,

                # Capture en mode promiscuous
                promiscuous_mode=True,

                snapshot_length=1536,
    )

    print("En attente des flows...")

    for flow in streamer:
        print("=" * 60)

        print("Flow capturé")
        print("Source IP :", flow.src_ip)
        print("Destination IP :", flow.dst_ip)
        print("Protocole :", flow.protocol)
        print("Port source :", flow.src_port)
        print("Port destination :", flow.dst_port)
        print("Paquets :", flow.bidirectional_packets)
        print("Octets :", flow.bidirectional_bytes)
        print("Durée :", flow.bidirectional_duration_ms)

    print("Fin de la capture.")

if __name__ == "__main__":
    main()