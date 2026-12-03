
import json
import logging
from multiprocessing import freeze_support

from src.config import settings

from src.interfaces.interface_service import get_network_interface
from src.capture.state_manager import (
    CollectorState,
    CollectorStateManager,
)
from src.capture.nfstream_service import NFStreamCaptureService
from src.processing.flow_handler import FlowHandler
from src.publisher.buffer import FlowBuffer


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    wifi = get_network_interface("Wi-Fi")

    print("Interface sélectionnée :", wifi.name)
    print("Source de capture :", wifi.capture_source)

    state_manager = CollectorStateManager()

    flow_handler = FlowHandler(
        collector_id=settings.collector_id
    )
    flow_buffer = FlowBuffer(
        max_size=settings.buffer_max_size
    )

    def handle_flow(flow):
        processed_flow = flow_handler.process(flow)
        added = flow_buffer.put(processed_flow)

        if added:
            print(
                f"Flow ajouté au buffer. "
                f"Taille : {flow_buffer.size}"
            )
        else:
            print("Attention : flow refusé, buffer plein !")

        print("\n========== FLOW JSON ==========")

        print(
            json.dumps(
                processed_flow,
                indent=4,
                ensure_ascii=False
            )
        )

    capture_service = NFStreamCaptureService(
        state_manager=state_manager,
        on_flow=handle_flow,
    )

    capture_service.start(
        source=wifi.capture_source,
        mode=CollectorState.MONITORING,
    )

    print("\nCapture démarrée.")
    print("État :", state_manager.state.value)

    try:
        input(
            "\nGénère du trafic réseau, "
            "puis appuie sur Entrée pour arrêter..."
        )

        stopped = capture_service.stop(timeout=70)

        if stopped:
            print("\nCapture arrêtée.")
            print("État :", state_manager.state.value)
            print("\nStatistiques du buffer :")
            print(flow_buffer.get_stats())
        else:
            print("\nArrêt non confirmé.")
            print("État :", state_manager.state.value)

    except KeyboardInterrupt:
        print("\nInterruption manuelle.")
        capture_service.stop(timeout=70)


if __name__ == "__main__":
    freeze_support()
    main()
