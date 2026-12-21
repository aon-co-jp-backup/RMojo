def show(n):
    print("n=%d|%5.2f|%-4d|%04d|%s|%x|%%" % (n, 3.14159, 7, 42, "hi", 255))

def main():
    show(5)
    print("a=%s b=%r" % ("x", "y"))
    print("only %d" % 7)

if __name__ == "__main__":
    main()
