# Copyright (c) 2025 Bytedance Ltd. and/or its affiliates

#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at

#      http://www.apache.org/licenses/LICENSE-2.0

#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#!/usr/bin/env python
"""Extract all full docker image names from all JSONL files in data/questions"""


import json
import os
import glob

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    questions_dir = os.path.join(script_dir, '..', 'data', 'questions')
    output_file = os.path.join(script_dir, '..', 'sample_images.txt')
    
    print(f"Reading JSONL files from: {questions_dir}")
    
    # Find all .jsonl files
    jsonl_files = glob.glob(os.path.join(questions_dir, '*.jsonl'))
    print(f"Found {len(jsonl_files)} JSONL file(s):")
    for f in jsonl_files:
        print(f"  - {os.path.basename(f)}")
    
    images_set = set()
    images = []
    
    # Read all jsonl files
    for jsonl_file in jsonl_files:
        with open(jsonl_file, 'r') as f:
            for line in f:
                data = json.loads(line)
                if 'environment' in data and 'docker_image' in data['environment']:
                    docker_image = data['environment']['docker_image']
                    if docker_image not in images_set:
                        images_set.add(docker_image)
                        images.append(docker_image)
    
    print(f"\nFound {len(images)} docker images")
    print(f"Writing to sample_images.txt...")
    
    with open(output_file, 'w') as f:
        for image in images:
            f.write(image + '\n')
    
    print(f"Done! Wrote {len(images)} images to sample_images.txt")
    
    # Show a sample
    if images:
        print(f"\nFirst few images:")
        for img in images[:5]:
            print(f"  {img}")
        print(f"\nLast few images:")
        for img in images[-5:]:
            print(f"  {img}")

if __name__ == '__main__':
    main()

