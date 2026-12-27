local f, e = loadfile(arg[1])
if not f then print(e) os.exit(1) end
