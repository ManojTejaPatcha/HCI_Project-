import sys
import os
from src.onboarding import collect_data, generate_qr
from src.model_trainer import train_user_model
from src.kiosk import KioskApp
from src.server import run_server

def main():
    print("\n" + "="*50)
    print("    ADAPTIVE GESTURE KIOSK SYSTEM")
    print("="*50)
    print("\n  1. Onboarding (New User)")
    print("  2. Kiosk Mode")
    print("  3. Profile Server (View on Phone)")
    print()
    
    choice = input("Select mode (1/2/3): ").strip()
    
    if choice == '1':
        print("\n--- ONBOARDING ---")
        name = input("Enter your name: ").strip()
        if not name:
            name = "User"
        
        print("\nStarting gesture recording...")
        print("Make sure the camera window is focused!")
        
        user_id = collect_data(name)
        
        if user_id:
            print("\n--- TRAINING MODEL ---")
            train_user_model(user_id)
            
            print("\n--- GENERATING QR ---")
            generate_qr(user_id, name)
            
            print("\n" + "="*50)
            print("ONBOARDING COMPLETE!")
            print("="*50)
            print(f"User: {name}")
            print(f"ID: {user_id}")
            print("\nNext steps:")
            print("  1. Run option 3 to start the profile server")
            print("  2. Scan QR code with your phone")
            print("  3. Run option 2 to use the kiosk")
        else:
            print("\nOnboarding cancelled or failed.")
            
    elif choice == '2':
        print("\n--- KIOSK MODE ---")
        print("Press 'L' to load last user")
        print("Press 'Q' to quit")
        print()
        app = KioskApp()
        app.run()
        
    elif choice == '3':
        print("\n--- PROFILE SERVER ---")
        run_server()
        
    else:
        print("Invalid choice. Please enter 1, 2, or 3.")

if __name__ == "__main__":
    main()
