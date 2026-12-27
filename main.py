import subprocess

while True:
    print("\n\n\nWelcome Rakesh Plz choice your option\n1.Reset the PIN \n2.Change the Face Recognition \n3. Test the Face (Face verification) \n4.Remove the Face Recognition \n5.chick the face data is there or not \n6.Exit")
    user_input = input("Enter your choice: ")
    if user_input == "1":
        subprocess.run(
            "python3 ~/Downloads/RustFace/browser-lock/set-pin.py",
            shell=True
        )
    elif user_input == "2":
        commands = [
            "cd ~/Downloads/RustFace",
            "./target/release/rustface enroll"
        ]
        for command in commands:
            subprocess.run(command, shell=True)
    elif user_input == "3":
        commands = [
            "cd ~/Downloads/RustFace",
            "./target/release/rustface verify-blink"
        ]
        for command in commands:
            subprocess.run(command, shell=True)
    elif user_input == "4":
        subprocess.run(
            "rm ~/.local/share/rustface/embeddings.txt",
            shell=True
        )
    elif user_input == "5":
        subprocess.run(
            "~/Downloads/RustFace/target/release/rustface status",
            shell=True
        )
    elif user_input == "6":
        print("Exiting the program.")
        break
    else:
        print("Invalid choice. Please enter a number between 1 and 6.")