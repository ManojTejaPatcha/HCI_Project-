# Adaptive Gesture Kiosk System

**A personalized gesture recognition system for touchless interaction**

---

## Overview

This system enables users to control kiosks using custom hand gestures. Each user trains their own personalized gesture recognition model, ensuring high accuracy and privacy.

### Key Features

- **Personalized Recognition**: Each user trains their own model on **5 custom gestures**
- **Privacy-Preserving**: All training happens locally, biometric data never uploaded
- **Real-Time Inference**: ~30+ FPS gesture recognition with <25ms latency
- **Mobile Integration**: QR codes for seamless user authentication
- **Contactless Interaction**: Hygienic alternative to touchscreens
- **Menu Ordering Flow**: Browse items, select/skip with gestures, checkout
- **Order History**: View past orders and gesture usage in your profile

---

## Quick Start

### Installation

```bash
# Clone repository
cd "c:\Users\hp\OneDrive - K L University\Desktop\HCI\newproject\newproject"

# Install dependencies
pip install -r requirements.txt
```

### 1. Onboard a New User

```bash
python main.py
# Select option: 1
# Enter your name
# Record 5 gestures by pressing 'r' for each:
#   1. Select - Add item to order
#   2. Confirm - Start menu / confirm action
#   3. Cancel - Cancel order / logout
#   4. Next - Skip to next item
#   5. Checkout - Complete order
```

**Output**: QR code saved to `data/users/<UUID>/qrcode.png`

### 2. Start Profile Server (Optional)

```bash
python main.py
# Select option: 3
# Server starts at http://<your-IP>:5000
```

View your profile on mobile by scanning the QR code. The profile shows:
- All recorded gestures with snapshots
- Order history with items and prices
- Gesture usage statistics

### 3. Run Kiosk (Menu Ordering)

```bash
python main.py
# Select option: 2
# Scan QR code or press 'l' to load last user
```

**Menu Flow**:
1. **Introduction Screen**: Shows instructions, use `Confirm` to start
2. **Menu Browsing**: 3 items shown
   - `Select` → Add current item to order & go to next
   - `Next` → Skip item without selecting & go to next
   - `Cancel` → Abort entire order
3. **Checkout Prompt**: After viewing all items
   - `Checkout` → Complete order (saved to profile)
   - `Cancel` → Discard order and logout

**All 5 Gestures**:
- **Select**: Add item to your order
- **Confirm**: Start menu navigation / confirm actions
- **Cancel**: Cancel order and logout
- **Next**: Skip to next item without selecting
- **Checkout**: Complete order and save

---

## Architecture

**3-Tier System**:

```
┌─────────────────┐
│ Tier 1:         │  User records gestures (Select/Confirm/Cancel)
│ Onboarding      │  → Trains personalized ML model locally
└────────┬────────┘  → Generates QR code with profile URL
         │
         ▼
┌─────────────────┐
│ Tier 2:         │  Flask server serves user profiles
│ Profile Server  │  → Displays gesture images on mobile
└────────┬────────┘  → Shares data with kiosk via filesystem
         │
         ▼
┌─────────────────┐
│ Tier 3:         │  Kiosk scans QR → loads model → recognizes gestures
│ Kiosk           │  → Real-time hand tracking with MediaPipe
└─────────────────┘  → Executes actions based on gestures
```

See [ARCHITECTURE_AUDIT.md](ARCHITECTURE_AUDIT.md) for details.

---

## Documentation

### User Guides
- **[ONBOARDING_AUDIT.md](ONBOARDING_AUDIT.md)** - Step-by-step onboarding walkthrough
- **[KIOSK_RUNBOOK.md](KIOSK_RUNBOOK.md)** - Kiosk operation guide with state transitions

### Technical Documentation
- **[ARCHITECTURE_AUDIT.md](ARCHITECTURE_AUDIT.md)** - 3-tier architecture verification
- **[PIPELINE_AUDIT.md](PIPELINE_AUDIT.md)** - Real-time inference pipeline (7 steps)
- **[TRAINER_COMPLIANCE.md](TRAINER_COMPLIANCE.md)** - Neural network architecture
- **[SERVER_API_CONTRACT.md](SERVER_API_CONTRACT.md)** - Flask API specification

### Deployment & Operations
- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Production deployment guide (Gunicorn, Nginx, PostgreSQL)
- **[PRIVACY_AUDIT.md](PRIVACY_AUDIT.md)** - Data handling & security practices
- **[ETHICS.md](ETHICS.md)** - Inclusivity, bias mitigation, GDPR compliance

### Development
- **[FUTURE_WORK.md](FUTURE_WORK.md)** - Roadmap (10 planned features)
- **[RESULTS_REPRODUCTION.md](RESULTS_REPRODUCTION.md)** - Benchmark predictions & methodology

### **[AUDIT_SUMMARY.md](AUDIT_SUMMARY.md)** - Comprehensive audit executive summary

---

## Performance Benchmarks

Run benchmarks to verify performance:

```bash
# Full benchmark suite
python benchmark.py --all

# Individual metrics
python benchmark.py --metric training_time
python benchmark.py --metric inference_latency
python benchmark.py --metric accuracy
python benchmark.py --metric portability
```

**Expected Results** (see [RESULTS_REPRODUCTION.md](RESULTS_REPRODUCTION.md)):
- **Accuracy**: 90-98% (personalized models)
- **Inference Latency**: 14-31ms per frame (~30-70 FPS)
- **Training Time**: 5-15 seconds (50 epochs, 300 samples)
- **QR → Active**: 0.5-2 seconds (model loading)

---

## Deployment

### Development (Current)
```bash
python main.py  # Select option 3 for server
```

### Production
```bash
# Install production dependencies
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 'src.server:app'
```

For complete production setup (Nginx, PostgreSQL, S3), see **[DEPLOYMENT.md](DEPLOYMENT.md)**.

---

## Privacy & Ethics

### Privacy Commitments
- ✅ **Local Training**: Models trained on-device, no cloud upload
- ✅ **No Raw Data Sharing**: Biometric landmarks (`raw_data.npy`) never exposed
- ✅ **User Control**: Delete your data anytime with `delete_user_data.py`

### Data Deletion (GDPR Right to Erasure)
```bash
# Delete specific user
python delete_user_data.py --user-id <UUID>

# Delete inactive users (90+ days)
python delete_user_data.py --inactive-days 90 --dry-run
```

### Bias Auditing
```bash
# Generate demographics template
python audit_bias.py --generate-template

# Run bias audit
python audit_bias.py --demographics test_demographics.json
```

See **[ETHICS.md](ETHICS.md)** for inclusivity limitations, mitigation strategies, and compliance details.

---

## File Structure

```
newproject/
├── main.py                      # Main entry point (onboarding/server/kiosk)
├── requirements.txt             # Python dependencies
├── src/
│   ├── onboarding.py            # Gesture data collection
│   ├── model_trainer.py         # Neural network training
│   ├── gesture_engine.py        # MediaPipe hand tracking
│   ├── server.py                # Flask profile server
│   └── kiosk.py                 # Gesture recognition interface
├── data/users/<UUID>/           # Per-user data (created on onboarding)
│   ├── profile.json             # User metadata
│   ├── raw_data.npy             # Training data (BIOMETRIC)
│   ├── model.h5                 # Trained model weights
│   ├── labels.json              # Gesture label mappings
│   ├── qrcode.png               # QR code for login
│   └── *.jpg                    # Gesture snapshots
├── test_gesture_engine.py       # Unit tests for hand tracker
├── benchmark.py                 # Performance measurement suite
├── delete_user_data.py          # GDPR compliance tool
├── audit_bias.py                # Fairness auditing tool
└── *.md                         # Documentation (see above)
```

---

## Dependencies

**Core**:
- Python 3.9+ (tested on 3.12)
- OpenCV 4.8.0.74 (computer vision)
- MediaPipe 0.10.3 (hand tracking)
- TensorFlow 2.13.0 (machine learning)
- Flask 2.3.2 (web server)

**See [requirements.txt](requirements.txt) for all dependencies**

**⚠️ Warning**: Dependencies are currently unpinned. For reproducible builds, pin versions:
```txt
opencv-python==4.8.0.74
mediapipe==0.10.3
tensorflow==2.13.0
numpy==1.24.3
qrcode[pil]==7.4.2
Pillow==10.0.0
flask==2.3.2
```

---

## Known Issues & Limitations

### Critical (Fix Before Production)
1. ❌ **Missing Flask in requirements.txt** - Server will fail without manual install
2. ❌ **No authentication** - Anyone with UUID can access profile
3. ❌ **Flask dev server** - Not suitable for production (use Gunicorn)
4. ❌ **No consent mechanism** - GDPR/BIPA compliance issue

### Non-Critical (Future Work)
5. ⚠️ **Missing 2nd Dropout layer** - Slight architecture deviation from paper
6. ⚠️ **No early stopping** - Training may overfit without validation
7. ⚠️ **No temporal smoothing** - Gesture predictions may be jittery
8. ⚠️ **Single-user kiosk** - Cannot support multiple simultaneous users

See **[TRAINER_COMPLIANCE.md](TRAINER_COMPLIANCE.md)** for patches.

---

## Testing

```bash
# Run unit tests
python test_gesture_engine.py

# Run bias audit
python audit_bias.py

# Run benchmarks
python benchmark.py --all
```

---

## Future Enhancements

**Documented in [FUTURE_WORK.md](FUTURE_WORK.md)**:

1. **Dynamic Gestures** - Swipes, circles (temporal patterns)
2. **Multi-User Support** - Simultaneous users at one kiosk
3. **Transfer Learning** - Faster training with pretrained models
4. **Federated Learning** - Privacy-preserving global model
5. **Security Tokens** - Authentication via session tokens
6. **Accessibility** - Audio feedback, adaptive gestures
7. **Cloud Deployment** - AWS/Azure/GCP (documented in DEPLOYMENT.md)
8. **UI/UX Improvements** - Modern interface with animations
9. **Extended Vocabulary** - Support >3 gestures (partially implemented)
10. **Third-Party Integrations** - Payment APIs, POS systems

---

## Contributing

Contributions welcome! Please:
1. Read **[ETHICS.md](ETHICS.md)** for responsible AI guidelines
2. Run bias audits on new features (`audit_bias.py`)
3. Update documentation for API changes
4. Follow existing code style

---

## License

_[Add appropriate license]_

---

## Citation

_[If this is accompanying a research paper, add citation]_

```bibtex
@article{gesture_kiosk_2025,
  title={Adaptive Gesture Kiosk System: Personalized Touchless Interaction},
  author={[Authors]},
  year={2025}
}
```

---

## Contact

For questions, issues, or security concerns:
- **Issues**: [GitHub Issues]
- **Security**: security@example.com _(update with actual contact)_
- **General**: [Contact Information]

---

## Acknowledgments

- **MediaPipe**: Google's hand tracking library
- **TensorFlow**: Machine learning framework
- **OpenCV**: Computer vision library
- **Flask**: Web framework

---

**Status**: ✅ Functional Prototype | ⚠️ Production Hardening Needed

See **[AUDIT_SUMMARY.md](AUDIT_SUMMARY.md)** for comprehensive audit results.
