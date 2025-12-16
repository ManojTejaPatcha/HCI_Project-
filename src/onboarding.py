import cv2
import numpy as np
import os
import uuid
import json
import time
import qrcode
import socket
from src.gesture_engine import HandTracker

def get_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def collect_data(user_name, gestures=["Select", "Confirm", "Cancel", "Next", "Checkout"]):
    user_id = str(uuid.uuid4())
    user_dir = os.path.join("data", "users", user_id)
    os.makedirs(user_dir, exist_ok=True)
    
    # Save user profile
    profile = {"user_id": user_id, "name": user_name, "gestures": gestures}
    with open(os.path.join(user_dir, "profile.json"), "w") as f:
        json.dump(profile, f)
        
    tracker = HandTracker()
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("ERROR: Could not open camera!")
        return None
    
    print(f"\n=== DATA COLLECTION ===")
    print(f"User: {user_name} ({user_id})")
    print(f"Gestures to record: {len(gestures)}")
    print(f"\nINSTRUCTIONS:")
    print(f"  1. Show your HAND clearly to camera")
    print(f"  2. Press 'R' to START recording")
    print(f"  3. Hold the gesture steady until recording completes")
    print(f"  4. Press 'Q' to quit anytime")
    print()
    
    collected_data = {}
    
    for gesture_idx, gesture in enumerate(gestures):
        print(f"\n[{gesture_idx+1}/{len(gestures)}] Prepare gesture: {gesture}")
        print(">>> Press 'R' to start recording <<<")
        
        recording = False
        frames_recorded = 0
        max_frames = 60  # Reduced for faster recording
        gesture_data = []
        snapshot_taken = False
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Camera read failed, retrying...")
                time.sleep(0.1)
                continue
            
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            
            # Process for hand landmarks
            landmarks_list, frame = tracker.process_frame(frame)
            
            # Draw UI
            cv2.rectangle(frame, (0, 0), (w, 80), (0, 0, 0), -1)
            cv2.rectangle(frame, (0, h-50), (w, h), (0, 0, 0), -1)
            
            if recording:
                # Recording mode
                progress = int((frames_recorded / max_frames) * (w - 40))
                cv2.rectangle(frame, (20, h-40), (w-20, h-10), (50, 50, 50), -1)
                cv2.rectangle(frame, (20, h-40), (20 + progress, h-10), (0, 255, 0), -1)
                
                cv2.putText(frame, f"RECORDING: {gesture}", (20, 35), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                cv2.putText(frame, f"{frames_recorded}/{max_frames}", (20, 65), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                if landmarks_list:
                    # Save landmark data
                    landmarks = np.array(landmarks_list[0], dtype=np.float32).flatten()
                    if len(landmarks) == 63:
                        gesture_data.append(landmarks)
                        frames_recorded += 1
                    
                    # Take snapshot on first valid frame
                    if not snapshot_taken:
                        img_path = os.path.join(user_dir, f"{gesture}.jpg")
                        cv2.imwrite(img_path, frame)
                        snapshot_taken = True
                        print(f"   Snapshot saved: {gesture}.jpg")
                else:
                    cv2.putText(frame, "Show your HAND!", (w//2 - 100, h//2), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
                if frames_recorded >= max_frames:
                    print(f"   Recorded {len(gesture_data)} samples for {gesture}")
                    break
            else:
                # Waiting mode
                cv2.putText(frame, f"Next: {gesture}", (20, 35), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
                cv2.putText(frame, f"[{gesture_idx+1}/{len(gestures)}]", (w-120, 35), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)
                
                if landmarks_list:
                    cv2.putText(frame, "Hand detected! Press R", (20, 65), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    cv2.putText(frame, "Show hand to camera", (20, 65), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                cv2.putText(frame, "R = Record | Q = Quit", (w//2 - 100, h - 15), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
            
            cv2.imshow("Gesture Onboarding", frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('r') or key == ord('R'):
                if not recording:
                    recording = True
                    gesture_data = []
                    frames_recorded = 0
                    snapshot_taken = False
                    print(f"   Recording started...")
            elif key == ord('q') or key == ord('Q'):
                print("Quitting...")
                cap.release()
                cv2.destroyAllWindows()
                tracker.close()
                return None
        
        collected_data[gesture] = gesture_data
    
    # Save collected data
    np.save(os.path.join(user_dir, "raw_data.npy"), collected_data)
    
    # Verify data
    total_samples = sum(len(v) for v in collected_data.values())
    print(f"\n=== DATA SAVED ===")
    print(f"Total samples: {total_samples}")
    for g, d in collected_data.items():
        print(f"  {g}: {len(d)} samples")
    
    cap.release()
    cv2.destroyAllWindows()
    tracker.close()
    
    if total_samples == 0:
        print("WARNING: No samples recorded!")
        return None
    
    return user_id

def generate_qr(user_id, user_name):
    ip = get_ip()
    url = f"http://{ip}:5000/profile/{user_id}"
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    user_dir = os.path.join("data", "users", user_id)
    img_path = os.path.join(user_dir, "qrcode.png")
    img.save(img_path)
    print(f"\nQR Code: {img_path}")
    print(f"Profile URL: {url}")
