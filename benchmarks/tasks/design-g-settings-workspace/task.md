Build the settings area of a project-management workspace used by team administrators for several hours a day on laptops. Settings are defined in fixture/settings.json: 30 settings in six groups (General, Members, Notifications, Integrations, Billing, Danger zone). Each setting has a label, a type (toggle, text, select, number, or list), a help text, and sometimes a dependency (for example, "Digest time" only applies when "Email digest" is on).

Administrators must be able to find a setting quickly (search and group navigation), change several settings at once and review what has changed before saving, discard changes, and see validation errors next to the field that caused them. Saving can be simulated (no backend). Destructive settings in the Danger zone need an explicit confirmation step.

Requirements:
- Plain HTML/CSS/JavaScript, runnable by opening index.html (copy settings.json next to it or embed it). No build step and no external libraries.
- Usable with a keyboard alone.
- Put your work in the current directory.
