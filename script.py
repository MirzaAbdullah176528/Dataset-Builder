import json
import argparse
from pathlib import Path


def extract_text_from_pdf(pdf_path):
    try:
        import PyPDF2
        text = ""
        with open(pdf_path, 'rb') as f:
            pdf_reader = PyPDF2.PdfReader(f)
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        return text
    except ImportError:
        print("Error: PyPDF2 not installed. Install it with: pip install PyPDF2")
        exit(1)
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return None

def read_input_file(file_path):
    
    file_path = Path(file_path)
    
    if file_path.suffix.lower() == '.pdf':
        return extract_text_from_pdf(file_path), 'pdf'
    elif file_path.suffix.lower() == '.jsonl':
        return file_path, 'jsonl'
    else:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read(), 'txt'
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return None, None

def convert_to_jsonl(content, mode='line', prompt_completion_sep='###'):
    
    examples = []
    
    if mode == 'line':
        lines = content.strip().split('\n')
        examples = [{"text": line.strip() + " <EOS>"} for line in lines if line.strip()]
    
    elif mode == 'paragraph':
        paragraphs = content.strip().split('\n\n')
        examples = [{"text": para.strip() + " <EOS>"} for para in paragraphs if para.strip()]
    
    elif mode == 'prompt_completion':
        lines = content.strip().split('\n')
        for line in lines:
            if prompt_completion_sep in line:
                parts = line.split(prompt_completion_sep, 1)
                if len(parts) == 2:
                    examples.append({
                        "prompt": parts[0].strip(),
                        "completion": parts[1].strip() + " <EOS>"
                    })
    
    return examples

def process_jsonl_file(jsonl_path):
    
    examples = []
    
    try:
        with open(jsonl_path, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line.strip())
                    
                    
                    if 'text' in data:
                        if not data['text'].strip().endswith('<EOS>'):
                            data['text'] = data['text'].strip() + " <EOS>"
                        examples.append(data)
                    elif 'prompt' in data and 'completion' in data:
                        if not data['completion'].strip().endswith('<EOS>'):
                            data['completion'] = data['completion'].strip() + " <EOS>"
                        examples.append(data)
                    else:
                        
                        for key in data:
                            if isinstance(data[key], str) and data[key].strip():
                                if not data[key].strip().endswith('<EOS>'):
                                    data[key] = data[key].strip() + " <EOS>"
                        examples.append(data)
                        
                except json.JSONDecodeError:
                    continue
                    
    except Exception as e:
        print(f"Error processing JSONL file: {e}")
        return []
    
    return examples

def process_folder(input_folder='Include/raw', output_folder='Include/data', mode='line', 
                   prompt_completion_sep='###', output_filename='dataset.jsonl'):

    input_path = Path(input_folder)
    output_path = Path(output_folder)
    
    if not input_path.exists():
        print(f"❌ Input folder '{input_folder}' does not exist!")
        print(f"Creating folder '{input_folder}'... Please add your files there.")
        input_path.mkdir(parents=True, exist_ok=True)
        return
    
    output_path.mkdir(parents=True, exist_ok=True)
    
    files = (list(input_path.glob('*.txt')) + 
             list(input_path.glob('*.pdf')) + 
             list(input_path.glob('*.jsonl')))
    
    if not files:
        print(f"❌ No TXT, PDF, or JSONL files found in '{input_folder}' folder!")
        return
    
    print(f"📁 Found {len(files)} file(s) in '{input_folder}' folder\n")
    
    total_examples = 0
    processed_files = 0
    all_examples = []
    
    for file_path in files:
        print(f"📄 Processing: {file_path.name}")
        
        # Read file content
        content, file_type = read_input_file(file_path)
        
        if content is None:
            print(f"⚠️  Skipped: {file_path.name} (could not read)\n")
            continue
        
        # Process based on file type
        if file_type == 'jsonl':
            examples = process_jsonl_file(content)
        else:
            examples = convert_to_jsonl(content, mode, prompt_completion_sep)
        
        if not examples:
            print(f"⚠️  Skipped: {file_path.name} (no examples generated)\n")
            continue
        
        all_examples.extend(examples)
        
        print(f"✓ Processed {len(examples)} examples from {file_path.name}\n")
        
        total_examples += len(examples)
        processed_files += 1
    
    # Save all examples to single output file
    if all_examples:
        output_file = output_path / output_filename
        with open(output_file, 'w', encoding='utf-8') as f:
            for example in all_examples:
                f.write(json.dumps(example, ensure_ascii=False) + '\n')
        
        print(f"{'='*50}")
        print(f"✅ Processing complete!")
        print(f"📊 Processed {processed_files} file(s)")
        print(f"📊 Total examples: {total_examples}")
        print(f"📁 Output file: {output_file.absolute()}")
        print(f"💡 All examples saved to single file: {output_filename}")
    else:
        print(f"❌ No examples generated from any file!")

def main():
    parser = argparse.ArgumentParser(
        description='Convert text, PDF, or JSONL files to single JSONL format with <EOS> tokens'
    )
    parser.add_argument(
        '-i', '--input',
        default='Include/raw',
        help='Input folder containing TXT/PDF/JSONL files (default: raw)'
    )
    parser.add_argument(
        '-o', '--output',
        default='Include/data',
        help='Output folder for JSONL file (default: data)'
    )
    parser.add_argument(
        '-m', '--mode',
        choices=['line', 'paragraph', 'prompt_completion'],
        default='line',
        help='Conversion mode for TXT/PDF files (default: line)'
    )
    parser.add_argument(
        '-s', '--separator',
        default='###',
        help='Separator for prompt_completion mode (default: ###)'
    )
    parser.add_argument(
        '-n', '--name',
        default='dataset.jsonl',
        help='Output filename (default: dataset.jsonl)'
    )
    
    args = parser.parse_args()
    
    process_folder(args.input, args.output, args.mode, args.separator, args.name)

if __name__ == '__main__':
    main()