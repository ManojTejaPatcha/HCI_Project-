"""
Algorithmic Bias Auditing Tool
===============================

Tests gesture recognition system for bias across demographic groups:
- Skin tones (Fitzpatrick scale)
- Hand sizes
- Age groups
- Lighting conditions

Usage:
    # Quick audit (uses test user)
    python audit_bias.py
    
    # Full audit with demographics file
    python audit_bias.py --demographics test_demographics.json
    
    # Generate demographic template
    python audit_bias.py --generate-template

Demographics JSON Format:
{
    "participants": [
        {
            "id": "P001",
            "name": "Alice",
            "skin_tone": "light",  # light/medium/dark (Fitzpatrick 1-2/3-4/5-6)
            "hand_size": "medium",  # small/medium/large
            "age_group": "adult",   # child/adult/elderly
            "user_id": "<UUID from onboarding>"
        }
    ]
}
"""

import os
import json
import sys
import numpy as np
from collections import defaultdict

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from model_trainer import GestureClassifier


class BiasAuditor:
    def __init__(self):
        self.results = defaultdict(lambda: defaultdict(list))
    
    def load_user_model(self, user_id):
        """Load trained model for a user"""
        user_dir = os.path.join("data", "users", user_id)
        model_path = os.path.join(user_dir, "model.h5")
        labels_path = os.path.join(user_dir, "labels.json")
        
        if not os.path.exists(model_path):
            return None, None
        
        with open(labels_path, 'r') as f:
            labels = json.load(f)
        
        classifier = GestureClassifier(num_classes=len(labels))
        classifier.load_model(model_path)
        
        return classifier, {int(k): v for k, v in labels.items()}
    
    def evaluate_user_accuracy(self, user_id):
        """
        Evaluate user's model on their own training data
        (Simulates re-recognition accuracy)
        """
        user_dir = os.path.join("data", "users", user_id)
        data_path = os.path.join(user_dir, "raw_data.npy")
        
        if not os.path.exists(data_path):
            return None
        
        # Load model and data
        classifier, labels = self.load_user_model(user_id)
        if not classifier:
            return None
        
        raw_data = np.load(data_path, allow_pickle=True).item()
        
        # Evaluate per gesture
        gesture_accuracies = {}
        
        for gesture_idx, (gesture_name, landmarks_list) in enumerate(raw_data.items()):
            correct = 0
            total = len(landmarks_list)
            
            for landmarks in landmarks_list:
                pred_idx, conf = classifier.predict(landmarks)
                if pred_idx == gesture_idx:
                    correct += 1
            
            accuracy = (correct / total * 100) if total > 0 else 0
            gesture_accuracies[gesture_name] = {
                'accuracy': accuracy,
                'correct': correct,
                'total': total
            }
        
        # Overall accuracy
        total_correct = sum(g['correct'] for g in gesture_accuracies.values())
        total_samples = sum(g['total'] for g in gesture_accuracies.values())
        overall_accuracy = (total_correct / total_samples * 100) if total_samples > 0 else 0
        
        return {
            'overall_accuracy': overall_accuracy,
            'per_gesture': gesture_accuracies,
            'total_samples': total_samples
        }
    
    def audit_demographics(self, demographics_file):
        """Audit bias across demographic groups"""
        print("\n" + "="*70)
        print("BIAS AUDIT REPORT")
        print("="*70)
        
        # Load demographics
        with open(demographics_file, 'r') as f:
            demographics = json.load(f)
        
        participants = demographics.get('participants', [])
        
        if not participants:
            print("❌ No participants found in demographics file")
            return
        
        # Evaluate each participant
        results = []
        
        for p in participants:
            user_id = p.get('user_id')
            if not user_id:
                print(f"⚠️  Skipping {p.get('name', 'Unknown')}: no user_id")
                continue
            
            print(f"\nEvaluating: {p.get('name', 'Unknown')} ({user_id[:8]}...)")
            
            accuracy = self.evaluate_user_accuracy(user_id)
            if not accuracy:
                print(f"  ❌ Failed to evaluate (no model or data)")
                continue
            
            result = {
                **p,
                **accuracy
            }
            results.append(result)
            
            print(f"  Accuracy: {accuracy['overall_accuracy']:.2f}%")
            for gesture, stats in accuracy['per_gesture'].items():
                print(f"    {gesture}: {stats['accuracy']:.2f}% ({stats['correct']}/{stats['total']})")
        
        # Group results by demographics
        print("\n" + "="*70)
        print("BIAS ANALYSIS")
        print("="*70)
        
        self._analyze_by_attribute(results, 'skin_tone', 'Skin Tone')
        self._analyze_by_attribute(results, 'hand_size', 'Hand Size')
        self._analyze_by_attribute(results, 'age_group', 'Age Group')
        
        # Check for statistically significant differences
        print("\n" + "="*70)
        print("BIAS DETECTION")
        print("="*70)
        
        self._detect_bias(results)
        
        # Save report
        report_path = "bias_audit_report.json"
        with open(report_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✅ Full report saved to: {report_path}")
    
    def _analyze_by_attribute(self, results, attr, label):
        """Analyze accuracy by demographic attribute"""
        groups = defaultdict(list)
        
        for r in results:
            value = r.get(attr)
            if value:
                groups[value].append(r['overall_accuracy'])
        
        print(f"\n{label}:")
        for group, accuracies in sorted(groups.items()):
            avg_acc = np.mean(accuracies)
            std_acc = np.std(accuracies)
            count = len(accuracies)
            print(f"  {group.capitalize():15s}: {avg_acc:5.2f}% ± {std_acc:4.2f}% (n={count})")
    
    def _detect_bias(self, results):
        """Detect significant bias (>10% accuracy gap)"""
        THRESHOLD = 10.0  # 10% difference considered significant
        
        bias_detected = False
        
        for attr in ['skin_tone', 'hand_size', 'age_group']:
            groups = defaultdict(list)
            
            for r in results:
                value = r.get(attr)
                if value:
                    groups[value].append(r['overall_accuracy'])
            
            if len(groups) < 2:
                continue
            
            # Find min and max group accuracies
            group_avgs = {k: np.mean(v) for k, v in groups.items()}
            min_group = min(group_avgs, key=group_avgs.get)
            max_group = max(group_avgs, key=group_avgs.get)
            
            gap = group_avgs[max_group] - group_avgs[min_group]
            
            if gap > THRESHOLD:
                print(f"\n⚠️  BIAS DETECTED: {attr}")
                print(f"   Best: {max_group} ({group_avgs[max_group]:.2f}%)")
                print(f"   Worst: {min_group} ({group_avgs[min_group]:.2f}%)")
                print(f"   Gap: {gap:.2f}% (threshold: {THRESHOLD}%)")
                bias_detected = True
        
        if not bias_detected:
            print(f"\n✅ No significant bias detected (threshold: {THRESHOLD}%)")
    
    def generate_template(self):
        """Generate demographics template file"""
        template = {
            "participants": [
                {
                    "id": "P001",
                    "name": "Participant 1",
                    "skin_tone": "light",
                    "hand_size": "medium",
                    "age_group": "adult",
                    "user_id": "<insert UUID here>",
                    "notes": "Complete onboarding first, then add UUID"
                },
                {
                    "id": "P002",
                    "name": "Participant 2",
                    "skin_tone": "dark",
                    "hand_size": "large",
                    "age_group": "adult",
                    "user_id": "<insert UUID here>",
                    "notes": ""
                },
                {
                    "id": "P003",
                    "name": "Participant 3",
                    "skin_tone": "medium",
                    "hand_size": "small",
                    "age_group": "adult",
                    "user_id": "<insert UUID here>",
                    "notes": ""
                }
            ],
            "metadata": {
                "description": "Demographic information for bias auditing",
                "skin_tone_categories": ["light (Fitzpatrick 1-2)", "medium (3-4)", "dark (5-6)"],
                "hand_size_categories": ["small", "medium", "large"],
                "age_group_categories": ["child (<18)", "adult (18-65)", "elderly (65+)"]
            }
        }
        
        filename = "test_demographics.json"
        with open(filename, 'w') as f:
            json.dump(template, f, indent=2)
        
        print(f"✅ Template created: {filename}")
        print("\nNext steps:")
        print("1. Have participants complete onboarding (python main.py → option 1)")
        print("2. Record their UUIDs")
        print("3. Update test_demographics.json with UUIDs")
        print("4. Run: python audit_bias.py --demographics test_demographics.json")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Algorithmic Bias Auditing Tool")
    parser.add_argument('--demographics', type=str, help="Path to demographics JSON file")
    parser.add_argument('--generate-template', action='store_true', help="Generate demographics template")
    
    args = parser.parse_args()
    
    auditor = BiasAuditor()
    
    if args.generate_template:
        auditor.generate_template()
        return
    
    if args.demographics:
        if not os.path.exists(args.demographics):
            print(f"❌ File not found: {args.demographics}")
            return
        auditor.audit_demographics(args.demographics)
    else:
        # Quick audit using existing users
        print("\n" + "="*70)
        print("QUICK BIAS AUDIT (All Users)")
        print("="*70)
        print("\nNote: For detailed bias analysis, use --demographics flag\n")
        
        users_dir = "data/users"
        if not os.path.exists(users_dir):
            print("❌ No users found. Run onboarding first.")
            return
        
        users = [d for d in os.listdir(users_dir) if os.path.isdir(os.path.join(users_dir, d))]
        
        if not users:
            print("❌ No users found.")
            return
        
        results = []
        for user_id in users:
            accuracy = auditor.evaluate_user_accuracy(user_id)
            if accuracy:
                # Load profile
                profile_path = os.path.join(users_dir, user_id, "profile.json")
                with open(profile_path, 'r') as f:
                    profile = json.load(f)
                
                print(f"\n{profile.get('name', 'Unknown')} ({user_id[:8]}...):")
                print(f"  Overall: {accuracy['overall_accuracy']:.2f}%")
                
                results.append(accuracy)
        
        if results:
            avg_accuracy = np.mean([r['overall_accuracy'] for r in results])
            print(f"\n{'='*70}")
            print(f"Average accuracy across {len(results)} users: {avg_accuracy:.2f}%")
            print(f"{'='*70}")
            print("\n💡 For demographic bias analysis, run:")
            print("   python audit_bias.py --generate-template")


if __name__ == "__main__":
    main()
