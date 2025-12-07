import os

log_folder = r'C:\Users\rahul\OneDrive\Desktop\INFRA\WD_STG_Logs\WD_STG_Logs'
accessible_files = []
inaccessible_files = []

for filename in os.listdir(log_folder):
    if filename.endswith('.log'):
        filepath = os.path.join(log_folder, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                f.read(1)  # Try to read first character
            accessible_files.append(filename)
        except Exception as e:
            inaccessible_files.append(f"{filename} - {repr(e)}")

print("Accessible .log files:")
for name in accessible_files:
    print(name)

print("\nInaccessible .log files:")
for name in inaccessible_files:
    print(name)
