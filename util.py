input_file = "./3rdAccData/DF_result_LMband.txt"
output_file = "./3rdAccData/DF_result_LMband_ref1.txt"

with open(input_file, "r", encoding="utf-8") as infile, open(output_file, "w", encoding="utf-8") as outfile:
    for line in infile:
        line = line.rstrip('\n')  # 줄바꿈 제거
        if line.startswith("1"):
            outfile.write(line)
        elif line.startswith("3"):
            outfile.write("\n")  # 내용 지우고 빈 줄로 유지
