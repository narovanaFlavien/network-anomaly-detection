
from src.capture.state_manager import (
    CollectorState,
    CollectorStateManager,
    InvalidStateTransition,
)


manager = CollectorStateManager()

print("État initial :", manager.state.value)

# Démarrer la surveillance
manager.transition_to(CollectorState.MONITORING)

print("Surveillance :", manager.state.value)

# Essayer de passer directement en TRAINING
try:
    manager.transition_to(CollectorState.TRAINING)

except InvalidStateTransition as error:
    print("Transition refusée :", error)

# Arrêter la surveillance
manager.transition_to(CollectorState.IDLE)

print("Après arrêt :", manager.state.value)

# Démarrer l'apprentissage
manager.transition_to(CollectorState.TRAINING)

print("Apprentissage :", manager.state.value)

# Arrêter l'apprentissage
manager.transition_to(CollectorState.IDLE)

print("État final :", manager.state.value)
