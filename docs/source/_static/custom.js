document.addEventListener("DOMContentLoaded", function () {
    // Wait for logo to load
    setTimeout(() => {
      const logos = document.querySelectorAll("img.logo__image");
      logos.forEach((logo) => {
        logo.style.maxHeight = "40px";
        logo.style.height = "40px";
        logo.style.border = "2px solid red";
        logo.style.background = "yellow";
      });
      if (logos.length === 0) {
        console.log("No logo found. Check your class or selector.");
      } else {
        console.log("Logo styled by custom.js");
      }
    }, 500);  // Allow for JS-injected logo
  });
  