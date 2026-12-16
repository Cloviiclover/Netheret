# Netheret Website Project
This project uses Flask.

## What is this?
This is a website created as a submission for the second task of the overall digital solution project. It allows users to create accounts for other users, create and manage support request, view archived support requests, view job progression, and view the knowledge base made for Tier 1 staff.

## How can I run this for myself?
If you want to run this you have two options. You could type and enter **"flask --app app run --debug"** in your terminal.

Or you could just run it by selecting a Python debugger, then select Flask, and then select the app.py file.

If you want to stop running it then press control and C in the terminal.

## How can I create an account to use the website?
In your terminal enter **"flask --app app create_user"**

Then you'll be prompted to enter the staff member's username.

After that you have to enter the password that account will use. **If you don't see your password while typing that is normal. It is a password protection system so you won't see your password at all.**

Once you've entered your password you'll be asked to confirm it.

Then lastly you have to enter what role the account will have. Your options are **Tier 1, Tier 2, Tier 3,** and **Manager.** They are not case sensitive.

After that your account will be created and you can now login and use the website!

## Important to know!!!
Unlike Tier 1-2 users, Tier 3 and Managers have unique pages exclusive to their role. So if you're planning to fully test this website make sure to create several accounts so that you can interact with all roles that exist and generally get the full experience of this website.
