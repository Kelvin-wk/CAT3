function validateForm() {
    const name = document.getElementById('name').value.trim();
    const dob = document.getElementById('date_of_birth').value;
    const dod = document.getElementById('date_of_death').value;
    const content = document.getElementById('content').value.trim();
    const author = document.getElementById('author').value.trim();

    if (!name || name.length < 2) {
        alert('Name is required and must be at least 2 characters long.');
        return false;
    }

    if (!dob || !dod) {
        alert('Please provide both dates.');
        return false;
    }

    const birthDate = new Date(dob);
    const deathDate = new Date(dod);

    if (Number.isNaN(birthDate.getTime()) || Number.isNaN(deathDate.getTime())) {
        alert('Please enter valid dates.');
        return false;
    }

    if (deathDate < birthDate) {
        alert('Date of death cannot be earlier than date of birth.');
        return false;
    }

    if (content.length < 20) {
        alert('Obituary content must be at least 20 characters long.');
        return false;
    }

    if (!author || author.length < 2) {
        alert('Author name is required.');
        return false;
    }

    return true;
}