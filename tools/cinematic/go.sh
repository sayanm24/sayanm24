enc(){ ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb48le -s $1 -r $2 -i - -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le" -c:v libx264 -preset veryfast -crf 6 $3; }
time ./name 0 400 1 1 | enc 1536x346 25 name.mkv
time ./bh 1 0 200 1 | enc 1024x474 25 bh.mkv
time ./skills 0 720 1 | enc 1200x780 20 skills.mkv
echo ALLDONE
