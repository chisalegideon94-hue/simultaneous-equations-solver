print("\nI'LL SOLVE YOUR SIMULTANEOUS EQUATIONS")
print("\nI'll be asking you questions one at a time, about coefficients and constants")
def Start():
    def get_number(prompt):
        while True:
            try:
                return float(input(prompt))
            except ValueError:
                print("\nThat is not a number. Try again")

    def Chip(all_variables):    
        string = str(all_variables)
        if string.endswith(".0"):
            string = int(string[:-2])
        else:
            string = float(string)
        return string

    def Chip_a_c(x_coefficients):    
        string = str(x_coefficients)
        if float(string) == 1:
            string = 'x'
        elif float(string) == -1:
            string = '-x'
        else:
            string = f'{string}x'
        return string

    def Chip_b_d(y_coefficients):    
        string = str(y_coefficients)
        if float(string) == 1:
            string = '+ y'
        elif float(string) == -1:
            string = '- y'
        elif float(string) < 0:
            string = f'- {string[1:]}y'
        else:
            string = f'+ {string}y'
        return string

    print("\nFirst equation: ")

    a = Chip(get_number("x-coefficient: "))
    b = Chip(get_number("y-coefficient: "))
    p = Chip(get_number("constant: "))
    print("\nSecond equation: ")
    c = Chip(get_number("x-coefficient: "))
    d = Chip(get_number("y-coefficient: "))
    q = Chip(get_number("constant: "))
    print(f"\nYour equations are:\n{Chip_a_c(a)} {Chip_b_d(b)} = {p}\n{Chip_a_c(c)} {Chip_b_d(d)} = {q}")

    epsilon = 1e-12
    det = a*d - b*c
    grad1 = -a/b if abs(b) > epsilon else None
    grad2 = -c/d if abs(d) > epsilon else None

    if abs(det) > epsilon:
        x = Chip((d*p - b*q)/det)
        y = Chip((a*q - c*p)/det)

        print("\nThe solutions are: ")
        print(f"x = {x}    y = {y}\n\n")

    else:
        if (abs(a*q - c*p) < epsilon and abs(d*p - b*q) < epsilon):
            print("\nThe equations are dependent, hence there's an infinite number of solutions\n")
        else:
            print("\nNo unique solution exists\n")
Start()

while True:
    message = input("\nEnter 'n' to continue or 'x' to quit:\n")
    if message == 'n':
        Start()
    elif message == 'x':
        print("Thank you for your time")
        break
    else:
        print("Enter a valid input")