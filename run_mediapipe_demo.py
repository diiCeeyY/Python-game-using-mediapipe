"""
run_mediapipe_demo.py
=====================
Petite démo en direct pour tester notre NOUVEAU module MediaPipeBlinkDetector.
Celui-ci est robuste aux mouvements de la tête !

Pour lancer :
    python run_mediapipe_demo.py

Contrôles :
    Q  → quitter
"""

from mediapipe_blink_detector import MediaPipeBlinkDetector


def on_blink(count: int):
    print(f"👁  Clignement n°{count} détecté !")


def main():
    print("=" * 60)
    print("  Détecteur de Clignements IA – propulsé par MediaPipe  ")
    print("  => Bougez la tête, ça marche quand même !             ")
    print("=" * 60)
    print("Contrôles : [Q] pour Quitter")
    print()

    detector = MediaPipeBlinkDetector(
        camera_index=0,
        consec_frames=2,
        on_blink=on_blink,
        show_window=True,
        ear_threshold=0.20,
    )

    try:
        detector.run()
    except RuntimeError as e:
        print(f"\n[ERREUR] Oups : {e}")
    finally:
        print(f"\nSession terminée. Vous avez cligné {detector.blink_count} fois au total !")


if __name__ == "__main__":
    main()
