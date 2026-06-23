              #AREAS
PI=3.14
r=float(input("Enter the radius \n"))
Ac=PI*r*r
l=int(input("Enter you length"))
w=int(input("Enter your width"))
Ar=l*w
print(f"Areac = {Ac} cm^2")
print(f"Arear = {Ar} cm^2")
if Ac==Ar:
    print("Your 2 areas are the same")
else:
    print("Your 2 areas are not equal")

                #AGE CHECK
print("           WELCOME TO OUR AGE DETERMINATION PROGRAM") 
marks=400
print("Pass" if marks>=400 else "Fail")
name=str(input("What's your name? ")) 
age=int(input("How old are you? ")) 
course=str(input("Which course you wanna take? "))
if age>=40:
    print(f"Hello {name}, You are too old for admission in {course} course")
elif age>=18:
    print(f"Congratulations🙌🙌🙌🎉🎉🎉🎉 {name}, you qualify for {course} course")
elif age<=10:
    print(f"Hello {name}, you're too young for {course} course")
elif age<=17:
    print(f" Hello {name}, You should be 18+ years to enroll in {course}")
elif age<0:
    print(f"Hello {name}, {age} is unrealistic age. Please enter a realistic age for {course} course")
else:
    print("Provide the asked valid information")
