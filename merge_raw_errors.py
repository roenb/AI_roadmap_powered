import os
import glob

def combine_txt_files(source_folder, output_file):
    """
    Combines all .txt files from the source folder into a single output file.
    Each file's content is preceded by its filename and separated by dashed lines.
    
    Args:
        source_folder (str): Path to the folder containing .txt files
        output_file (str): Path to the output file where combined content will be saved
    """
    # Check if source folder exists
    if not os.path.exists(source_folder):
        print(f"Error: Source folder '{source_folder}' does not exist.")
        return False
    
    # Get all .txt files in the folder
    txt_files = glob.glob(os.path.join(source_folder, "*.txt"))
    
    if not txt_files:
        print(f"No .txt files found in '{source_folder}'.")
        return False
    
    # Create the output file
    with open(output_file, 'w', encoding='utf-8') as output:
        for i, file_path in enumerate(txt_files):
            file_name = os.path.basename(file_path)
            
            # Add separator before content (except for the first file)
            if i > 0:
                output.write("\n" + "-" * 80 + "\n\n")
            
            # Write the filename
            output.write(f"FILE: {file_name}\n\n")
            
            # Read and write the file content
            try:
                with open(file_path, 'r', encoding='utf-8') as input_file:
                    content = input_file.read()
                    output.write(content)
            except Exception as e:
                output.write(f"Error reading this file: {str(e)}")
    
    print(f"Successfully combined {len(txt_files)} files into '{output_file}'.")
    return True

# Example usage
if __name__ == "__main__":
    # Path to the source folder containing the .txt files
    source_folder = r"F:\developerfolder\1_1_time_management_system\user-stories\.story_history\20250512_210544\enhancement_errors"
    
    # Path for the output file
    output_file = "combined_error_files.txt"
    
    combine_txt_files(source_folder, output_file)