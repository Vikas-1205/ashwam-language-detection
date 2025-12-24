#!/usr/bin/env python3
import argparse
import json
import sys
from language_detection_tool.detector import Detector

def main():
    parser = argparse.ArgumentParser(description="Language Detection Tool")
    parser.add_argument("--input", "--in", required=True, help="Input JSONL file")
    parser.add_argument("--output", "--out", required=True, help="Output JSONL file")
    
    args = parser.parse_args()
    
    detector = Detector()
    
    try:
        with open(args.input, 'r', encoding='utf-8') as fin, \
             open(args.output, 'w', encoding='utf-8') as fout:
            
            for line in fin:
                line = line.strip()
                if not line:
                    continue
                
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    print("Skipping invalid JSON record", file=sys.stderr)
                    continue
                
                text = data.get("text", "")
                result = detector.detect(text)
                
                output_record = {
                    "id": data.get("id"),
                    "primary_language": result["primary_language"],
                    "script": result["script"],
                    "confidence": result["confidence"],
                    "evidence": result["evidence"]
                }
                
                fout.write(json.dumps(output_record, ensure_ascii=False) + "\n")
                
        print(f"Processing complete. Results written to {args.output}")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
