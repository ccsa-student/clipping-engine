def counted(what):
    shown = [0]

    def told(share):
        tenth = min(int(share * 10 + 1e-6), 10)
        if tenth > shown[0]:
            shown[0] = tenth
            print(f"  {what}, {tenth * 10}%")
    return told
