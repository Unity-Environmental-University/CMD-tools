import os
import re

def convert_srt_to_txt(srt_filename):
    stem, extension = os.path.splitext(srt_filename)
    if extension.lower() != '.srt':
        raise ValueError('Please choose an SRT file.')
    txt_filename = stem + '.txt'

    output = []
    with open(srt_filename, 'r', encoding='utf-8') as srt_file:
        for line in srt_file:
            # Remove lines that are just timecodes or sequence numbers
            stripped_line = line.strip()
            if stripped_line and not stripped_line.isdigit() and '-->' not in stripped_line:
                output.append(stripped_line)

    # Create the output only after reading the input, and never replace a transcript.
    raw_out_text = '\n'.join(output)
    with open(txt_filename, 'x', encoding='utf-8') as txt_file:
        txt_file.write(re.sub(r'\s*\n\s*([a-z]\w+)', r' \1', raw_out_text))
    print(raw_out_text)
    print(f'Converted "{srt_filename}" to "{txt_filename}"')

def select_file():
    from tkinter.filedialog import askopenfilename
    return askopenfilename(filetypes=[('SubRip subtitles', ('*.srt', '*.SRT'))])

if __name__ == "__main__":
    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()  # Hide the Tkinter root window

    root.attributes('-topmost', True)
    root.update()

    srt_file = select_file()
    if srt_file:
        try:
            convert_srt_to_txt(srt_file)
        except FileExistsError as error:
            messagebox.showerror('Transcript already exists', f'Move or rename "{error.filename}" before converting.')
        except (ValueError, OSError) as error:
            messagebox.showerror('Conversion failed', str(error))
