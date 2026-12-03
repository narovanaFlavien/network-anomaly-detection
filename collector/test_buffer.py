
import logging

from src.config import settings
from src.publisher.buffer import FlowBuffer

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def main():
    buffer = FlowBuffer(max_size=3)

    # 1. Ajouter trois flows
    flow1 = {"flow_sequence": 1, "src_ip": "192.168.1.10"}
    flow2 = {"flow_sequence": 2, "src_ip": "192.168.1.11"}
    flow3 = {"flow_sequence": 3, "src_ip": "192.168.1.12"}

    print("\n--- Ajout des flows ---")

    print("Flow 1 :", buffer.put(flow1))
    print("Flow 2 :", buffer.put(flow2))
    print("Flow 3 :", buffer.put(flow3))

    print("Statistiques :", buffer.get_stats())

    # 2. Essayer d'ajouter un quatrième flow
    print("\n--- Test du buffer plein ---")

    flow4 = {"flow_sequence": 4, "src_ip": "192.168.1.13"}

    print("Flow 4 :", buffer.put(flow4))
    print("Statistiques :", buffer.get_stats())

    # 3. Récupérer un batch sans supprimer
    print("\n--- Récupération d'un batch ---")

    batch = buffer.peek_batch(batch_size=2)

    print("Batch récupéré :", batch)
    print("Taille du buffer :", buffer.size)

    # 4. Simuler un envoi réussi
    print("\n--- Confirmation de transmission ---")

    confirmed = buffer.acknowledge(batch)

    print("Confirmation :", confirmed)
    print("Statistiques :", buffer.get_stats())

    # 5. Vérifier les flows restants
    print("\n--- Flows restants ---")

    remaining = buffer.peek_batch(batch_size=10)

    print("Flows :", remaining)
    print("Buffer vide :", buffer.is_empty)


if __name__ == "__main__":
    main()
