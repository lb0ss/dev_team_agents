A to-do list web app for a single user.

Stack: a Svelte frontend (Vite, TypeScript) and a Node.js backend (Express, TypeScript), with tasks stored in a JSON file.

Features:
- Add a task. The text input is labelled "New task" and the button says "Add".
- Mark a task as done or not done with a checkbox, labelled with the task's text.
- Delete a task with a button labelled "Delete".
- Show how many tasks are left, as "N tasks left".

Tasks are saved by the backend, so they are still there after the page is reloaded.
The backend serves the built frontend and the API from one server on port 8000, with the API under /api.
