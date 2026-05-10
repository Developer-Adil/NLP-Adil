function showLoader(){
    const loader = document.getElementById('loader');
    if(loader){ loader.classList.remove('hidden'); }
}

document.querySelectorAll('.file-box input').forEach(input => {
    input.addEventListener('change', function(){
        const label = this.closest('.file-box').querySelector('strong');
        if(this.files.length){ label.textContent = this.files[0].name; }
    });
});
