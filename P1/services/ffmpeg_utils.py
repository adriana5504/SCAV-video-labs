import subprocess

class FFmpegUtils:
    # (Exercise 4)
    def resize(self, input_path, width, height, output_path):
            
            subprocess.run(["ffmpeg", "-i", input_path, "-vf", f"scale={width}:{height}", output_path], shell=True)
    
    def resize_mitat(self, input_path, output_path):
        
        subprocess.run(["ffmpeg", "-i", input_path, "-vf", "scale=iw/2:ih/2", output_path], shell=True)


    # Alomillor hauriem d'afegir alguna nova funció perque es user pugui elegir per quant vol disminuir o augmentar sa resolucio de sa imatge