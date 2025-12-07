import os

folder_path = r'R:\PYTHON\PF_MAKER\DATA_WORKDONE\OUTPUT_COMB'
output_file_path = os.path.join(folder_path, 'count_results.txt')

results = []

try:
    files = os.listdir(folder_path)
except FileNotFoundError:
    print(f"Folder not found: {folder_path}")
    exit(1)

for file_name in files:
    if file_name.endswith('.txt'):
        file_path = os.path.join(folder_path, file_name)
        pass_count = 0
        failed_count = 0
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                for line in file:
                    if 'Failed spread check' in line:
                        failed_count += 1
                    elif ':' in line and 'FairPrice' in line:
                        pass_count += 1
        except Exception as e:
            print(f"Error reading file {file_name}: {e}")
            continue
        results.append((file_name, pass_count, failed_count))

# Print to terminal and write output file
with open(output_file_path, 'w', encoding='utf-8') as out_file:
    for result in results:
        line = f"{result[0]} Pass_Count: {result[1]} Failed_Count: {result[2]}"
        print(line)
        out_file.write(line + "\n")

print(f"\nResults saved to: {output_file_path}")
