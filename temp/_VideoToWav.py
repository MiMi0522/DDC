import os
import sys

# Window Lib Path
sys.path.append("c:\python311\lib\site-packages")

# Mac Lib Path
#

from moviepy.editor import VideoFileClip

class VideoToWav():
    def __init__(self, url, resultDir):
        self.url = url  
        self.output = resultDir
        
    def videoToWav(self):
        if not os.path.exists(self.output):
            os.makedirs(self.output)    

        fileNames = os.listdir(self.url)
        for fileName in fileNames:
            video_clip = VideoFileClip(self.url + fileName)
            audio_clip = video_clip.audio

            writeName = self.output + fileName[:-4] + ".wav"
            audio_clip.write_audiofile(writeName)
            print(f"movie to .wav: " + writeName)
               


dir = "./Resource/Video/"
resultDir = "./output/wav/"
MSS = VideoToWav(dir, resultDir)
MSS.videoToWav()


