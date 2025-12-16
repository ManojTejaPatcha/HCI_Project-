import cv2
import numpy as np
import os
import json
import time
from src.gesture_engine import HandTracker
from src.model_trainer import GestureClassifier

# Sample menu items for the kiosk
MENU_ITEMS = [
    {"name": "Burger", "price": 5.99, "description": "Beef burger with cheese"},
    {"name": "Pizza", "price": 8.99, "description": "Pepperoni pizza"},
    {"name": "Salad", "price": 4.99, "description": "Fresh garden salad"},
]

class KioskApp:
    def __init__(self):
        self.tracker = HandTracker()
        self.classifier = None
        self.labels = {}
        self.user_profile = None
        self.user_dir = None
        self.state = "ATTRACT"
        self.action_cooldown = 0
        self.cooldown_max = 40
        
        # Menu state
        self.current_item_index = 0
        self.selected_items = []
        self.gesture_log = []
        
        # Gesture images cache
        self.gesture_images = {}
        
    def load_gesture_images(self):
        """Load gesture images for display"""
        self.gesture_images = {}
        if not self.user_dir:
            return
        for gesture in self.user_profile.get("gestures", []):
            img_path = os.path.join(self.user_dir, f"{gesture}.jpg")
            if os.path.exists(img_path):
                img = cv2.imread(img_path)
                if img is not None:
                    img = cv2.resize(img, (80, 60))
                    self.gesture_images[gesture] = img
        
    def load_user(self, user_id):
        self.user_dir = os.path.join("data", "users", user_id)
        if not os.path.exists(self.user_dir):
            print("User not found.")
            return False
            
        profile_path = os.path.join(self.user_dir, "profile.json")
        labels_path = os.path.join(self.user_dir, "labels.json")
        model_path = os.path.join(self.user_dir, "model.h5")
        
        if not (os.path.exists(profile_path) and os.path.exists(labels_path) and os.path.exists(model_path)):
            print(f"Incomplete profile for user {user_id}.")
            return False

        with open(profile_path, "r") as f:
            self.user_profile = json.load(f)
        with open(labels_path, "r") as f:
            self.labels = json.load(f)
            self.labels = {int(k): v for k, v in self.labels.items()}
            
        print(f"Labels: {self.labels}")
            
        self.classifier = GestureClassifier(num_classes=len(self.labels))
        self.classifier.load_model(model_path)
        self.load_gesture_images()
        
        self.current_item_index = 0
        self.selected_items = []
        self.gesture_log = []
        self.state = "INTRO"
        
        # Show user info and profile URL
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(('10.255.255.255', 1))
            ip = s.getsockname()[0]
            s.close()
        except:
            ip = 'localhost'
        
        user_id = self.user_profile.get('user_id', os.path.basename(self.user_dir))
        print(f"\n>>> Loaded user: {self.user_profile['name']}")
        print(f">>> Profile: http://{ip}:5000/profile/{user_id}")
        return True
    
    def save_order(self):
        if self.user_profile and self.selected_items:
            order_data = {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "items": self.selected_items,
                "total": sum(item["price"] for item in self.selected_items),
                "gestures_used": self.gesture_log
            }
            orders_path = os.path.join(self.user_dir, "orders.json")
            orders = []
            if os.path.exists(orders_path):
                with open(orders_path, "r") as f:
                    orders = json.load(f)
            orders.append(order_data)
            with open(orders_path, "w") as f:
                json.dump(orders, f, indent=2)
            
            # Get IP for profile URL
            import socket
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(('10.255.255.255', 1))
                ip = s.getsockname()[0]
                s.close()
            except:
                ip = 'localhost'
            
            user_id = self.user_profile.get('user_id', os.path.basename(self.user_dir))
            profile_url = f"http://{ip}:5000/profile/{user_id}"
            
            print(f"\n{'='*50}")
            print(f"ORDER SAVED!")
            print(f"Items: {len(self.selected_items)} | Total: ${order_data['total']:.2f}")
            print(f"\nView your order at:")
            print(f"  {profile_url}")
            print(f"{'='*50}\n")
    
    def log_gesture(self, gesture_name, action_context):
        self.gesture_log.append({
            "gesture": gesture_name,
            "context": action_context,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        })

    def run(self):
        cap = cv2.VideoCapture(0)
        detector = cv2.QRCodeDetector()
        
        complete_timer = 0
        order_success = True
        
        print("\n=== GESTURE KIOSK STARTED ===")
        print("Press 'l' to load last user")
        print("Press 'q' to quit")
        print("Keyboard: y=start, s=select, n=next, c=cancel, o=checkout")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            
            if self.action_cooldown > 0:
                self.action_cooldown -= 1
            
            # ===== ATTRACT STATE =====
            if self.state == "ATTRACT":
                # QR code detection with error handling
                data = None
                bbox = None
                try:
                    data, bbox, _ = detector.detectAndDecode(frame)
                except cv2.error:
                    pass  # Ignore QR detection errors
                
                # Overlay
                overlay = frame.copy()
                cv2.rectangle(overlay, (0, 0), (w, 70), (20, 20, 30), -1)
                cv2.rectangle(overlay, (0, h-60), (w, h), (20, 20, 30), -1)
                frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)
                
                cv2.putText(frame, "GESTURE KIOSK - Scan QR to Login", (w//2 - 200, 45), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
                
                # QR Guide box
                box_size = 180
                cv2.rectangle(frame, (w//2-box_size//2, h//2-box_size//2), 
                             (w//2+box_size//2, h//2+box_size//2), (0, 255, 0), 2)
                cv2.putText(frame, "QR Here", (w//2-40, h//2-box_size//2-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                cv2.putText(frame, "Press 'L' to load last user", (w//2 - 130, h - 25), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
                
                if data:
                    user_id = None
                    try:
                        user_data = json.loads(data)
                        user_id = user_data.get("user_id")
                    except:
                        if "/profile/" in data:
                            user_id = data.split("/profile/")[1].strip()
                    if user_id and self.load_user(user_id):
                        cv2.putText(frame, "LOGIN SUCCESS!", (w//2-100, h//2), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                        cv2.imshow("Kiosk", frame)
                        cv2.waitKey(1000)
                        
            # ===== INTRO STATE =====
            elif self.state == "INTRO":
                # Camera takes 70% of screen, info on right
                cam_width = int(w * 0.65)
                
                # Process gestures on camera area
                landmarks_list, frame = self.tracker.process_frame(frame)
                
                # Dark panel on right for info
                cv2.rectangle(frame, (cam_width, 0), (w, h), (30, 30, 40), -1)
                
                # Title
                cv2.putText(frame, f"Welcome {self.user_profile['name']}!", (cam_width + 10, 35), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
                cv2.putText(frame, "3 menu items ahead", (cam_width + 10, 65), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
                
                cv2.putText(frame, "Show ANY gesture", (cam_width + 10, 100), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(frame, "to START", (cam_width + 10, 125), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                cv2.putText(frame, "Or press 'Y'", (cam_width + 10, 160), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
                
                # Show detection status
                if landmarks_list:
                    idx, conf = self.classifier.predict(landmarks_list[0])
                    gesture_name = self.labels.get(idx, "Unknown")
                    
                    # Big status on camera area
                    cv2.putText(frame, f"DETECTED: {gesture_name}", (20, 40), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(frame, f"Confidence: {conf:.0%}", (20, 75), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    
                    # ANY gesture above 40% starts the menu
                    if conf > 0.4 and self.action_cooldown == 0:
                        self.log_gesture(gesture_name, "Start menu")
                        print(f">>> {gesture_name} detected - STARTING MENU")
                        self.state = "MENU"
                        self.current_item_index = 0
                        self.action_cooldown = self.cooldown_max
                else:
                    cv2.putText(frame, "Show your HAND", (20, 40), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                               
            # ===== MENU STATE =====
            elif self.state == "MENU":
                current_item = MENU_ITEMS[self.current_item_index]
                
                # Camera takes most of screen
                cam_width = int(w * 0.6)
                
                # Process gestures
                landmarks_list, frame = self.tracker.process_frame(frame)
                
                # Panel on right
                cv2.rectangle(frame, (cam_width, 0), (w, h), (30, 30, 40), -1)
                
                # Item info
                cv2.putText(frame, f"Item {self.current_item_index + 1}/3", (cam_width + 10, 35), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                           
                cv2.putText(frame, current_item["name"], (cam_width + 10, 75), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.putText(frame, f"${current_item['price']:.2f}", (cam_width + 10, 105), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.putText(frame, current_item["description"], (cam_width + 10, 130), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)
                
                # Cart
                cv2.putText(frame, f"Cart: {len(self.selected_items)}", (cam_width + 10, 170), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                
                # Instructions
                y = 210
                cv2.putText(frame, "GESTURES:", (cam_width + 10, y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)
                cv2.putText(frame, "SELECT/CONFIRM", (cam_width + 10, y+25), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                cv2.putText(frame, "  = Add & Next", (cam_width + 10, y+45), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)
                cv2.putText(frame, "NEXT", (cam_width + 10, y+70), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                cv2.putText(frame, "  = Skip", (cam_width + 10, y+90), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                cv2.putText(frame, "CANCEL", (cam_width + 10, y+115), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                cv2.putText(frame, "  = Abort", (cam_width + 10, y+135), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
                
                cv2.putText(frame, "Keys: S/N/C", (cam_width + 10, h - 20), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)
                
                # Gesture detection
                if landmarks_list:
                    idx, conf = self.classifier.predict(landmarks_list[0])
                    gesture_name = self.labels.get(idx, "Unknown")
                    
                    # Show on camera
                    cv2.putText(frame, f"GESTURE: {gesture_name} ({conf:.0%})", (20, 40), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    
                    if conf > 0.4 and self.action_cooldown == 0:
                        # Map gestures to actions
                        if gesture_name in ["Select", "Confirm", "Checkout"]:
                            # ADD and move next
                            if current_item not in self.selected_items:
                                self.selected_items.append(current_item)
                            self.log_gesture(gesture_name, f"Selected {current_item['name']}")
                            print(f">>> SELECTED: {current_item['name']}")
                            self.current_item_index += 1
                            if self.current_item_index >= len(MENU_ITEMS):
                                self.state = "CHECKOUT_PROMPT"
                            self.action_cooldown = self.cooldown_max
                            
                        elif gesture_name == "Next":
                            # SKIP
                            self.log_gesture("Next", f"Skipped {current_item['name']}")
                            print(f">>> SKIPPED: {current_item['name']}")
                            self.current_item_index += 1
                            if self.current_item_index >= len(MENU_ITEMS):
                                self.state = "CHECKOUT_PROMPT"
                            self.action_cooldown = self.cooldown_max
                            
                        elif gesture_name == "Cancel":
                            self.log_gesture("Cancel", "Cancelled")
                            print(">>> CANCELLED")
                            order_success = False
                            self.state = "COMPLETE"
                            complete_timer = 60
                            self.action_cooldown = self.cooldown_max
                else:
                    cv2.putText(frame, "Show HAND gesture", (20, 40), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                               
            # ===== CHECKOUT STATE =====
            elif self.state == "CHECKOUT_PROMPT":
                cam_width = int(w * 0.6)
                landmarks_list, frame = self.tracker.process_frame(frame)
                
                cv2.rectangle(frame, (cam_width, 0), (w, h), (30, 30, 40), -1)
                
                cv2.putText(frame, "CHECKOUT", (cam_width + 10, 40), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
                
                if self.selected_items:
                    y = 80
                    total = 0
                    for item in self.selected_items:
                        cv2.putText(frame, f"* {item['name']}", (cam_width + 10, y), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                        cv2.putText(frame, f"${item['price']:.2f}", (cam_width + 120, y), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                        total += item["price"]
                        y += 25
                    cv2.putText(frame, f"TOTAL: ${total:.2f}", (cam_width + 10, y + 15), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    cv2.putText(frame, "No items", (cam_width + 10, 80), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
                
                cv2.putText(frame, "ANY gesture =", (cam_width + 10, h - 80), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                cv2.putText(frame, "COMPLETE ORDER", (cam_width + 10, h - 55), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(frame, "Or 'C' to cancel", (cam_width + 10, h - 25), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
                
                if landmarks_list:
                    idx, conf = self.classifier.predict(landmarks_list[0])
                    gesture_name = self.labels.get(idx, "Unknown")
                    
                    cv2.putText(frame, f"GESTURE: {gesture_name} ({conf:.0%})", (20, 40), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    
                    if conf > 0.4 and self.action_cooldown == 0:
                        if gesture_name == "Cancel":
                            self.log_gesture("Cancel", "Cancelled at checkout")
                            print(">>> CANCELLED at checkout")
                            order_success = False
                        else:
                            # ANY other gesture = checkout
                            self.log_gesture(gesture_name, "Completed order")
                            print(">>> ORDER COMPLETE!")
                            self.save_order()
                            order_success = True
                        self.state = "COMPLETE"
                        complete_timer = 90
                        self.action_cooldown = self.cooldown_max
                else:
                    cv2.putText(frame, "Show gesture to complete", (20, 40), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                               
            # ===== COMPLETE STATE =====
            elif self.state == "COMPLETE":
                if order_success:
                    cv2.rectangle(frame, (0, 0), (w, h), (0, 100, 0), -1)
                    cv2.putText(frame, "ORDER COMPLETE!", (w//2 - 180, h//2), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
                    if self.selected_items:
                        total = sum(item["price"] for item in self.selected_items)
                        cv2.putText(frame, f"{len(self.selected_items)} items - ${total:.2f}", 
                                   (w//2 - 100, h//2 + 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (200, 255, 200), 2)
                else:
                    cv2.rectangle(frame, (0, 0), (w, h), (0, 0, 100), -1)
                    cv2.putText(frame, "CANCELLED", (w//2 - 100, h//2), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
                
                complete_timer -= 1
                if complete_timer <= 0:
                    self.state = "ATTRACT"
                    self.user_profile = None
                    self.user_dir = None
                    self.classifier = None
                    self.selected_items = []
                    self.gesture_log = []
                    self.current_item_index = 0
                    self.gesture_images = {}
                    
            # ===== DISPLAY & KEY HANDLING =====
            cv2.imshow("Kiosk", frame)
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('l') and self.state == "ATTRACT":
                users_dir = os.path.join("data", "users")
                if os.path.exists(users_dir):
                    users = sorted(os.listdir(users_dir), 
                                   key=lambda x: os.path.getmtime(os.path.join(users_dir, x)), 
                                   reverse=True)
                    for uid in users:
                        if self.load_user(uid):
                            break
            elif key == ord('y') and self.state == "INTRO":
                print(">>> KEY: Starting menu")
                self.state = "MENU"
                self.action_cooldown = self.cooldown_max
            elif key == ord('s') and self.state == "MENU" and self.action_cooldown == 0:
                current_item = MENU_ITEMS[self.current_item_index]
                if current_item not in self.selected_items:
                    self.selected_items.append(current_item)
                self.log_gesture("Select", f"Selected {current_item['name']} (key)")
                print(f">>> KEY SELECTED: {current_item['name']}")
                self.current_item_index += 1
                if self.current_item_index >= len(MENU_ITEMS):
                    self.state = "CHECKOUT_PROMPT"
                self.action_cooldown = self.cooldown_max
            elif key == ord('n') and self.state == "MENU" and self.action_cooldown == 0:
                current_item = MENU_ITEMS[self.current_item_index]
                self.log_gesture("Next", f"Skipped {current_item['name']} (key)")
                print(f">>> KEY SKIPPED: {current_item['name']}")
                self.current_item_index += 1
                if self.current_item_index >= len(MENU_ITEMS):
                    self.state = "CHECKOUT_PROMPT"
                self.action_cooldown = self.cooldown_max
            elif key == ord('c') and self.state in ["INTRO", "MENU", "CHECKOUT_PROMPT"]:
                print(">>> KEY CANCELLED")
                order_success = False
                self.state = "COMPLETE"
                complete_timer = 60
            elif key == ord('o') and self.state == "CHECKOUT_PROMPT":
                print(">>> KEY CHECKOUT")
                self.save_order()
                order_success = True
                self.state = "COMPLETE"
                complete_timer = 90
                
        cap.release()
        cv2.destroyAllWindows()
        self.tracker.close()

if __name__ == "__main__":
    app = KioskApp()
    app.run()
