document.getElementById('triggerWebhook').addEventListener('click', function() {
  fetch('https://hook.us1.make.com/qmvw5ooln4uewr8i2lhvsgtn13cnciaw', {
      method: 'POST',
      headers: {
          'Content-Type': 'application/json'
      },
      body: JSON.stringify({
          message: "Webhook triggered from Chrome extension!"
      })
  })
  .then(response => {
      console.log('Response status:', response.status);
      const status = response.status; // Save the status to use later
      return response.text().then(text => {
          try {
              return { body: JSON.parse(text), status: status };
          } catch {
              return { body: text, status: status }; // Return the plain text if JSON parsing fails
          }
      });
  })
  .then(({ body, status }) => {
      console.log('Response body:', body);
      if (status === 200) {
          alert('Webhook triggered successfully!');
      } else {
          alert(`Failed to trigger webhook. Status: ${status}, Response: ${body}`);
      }
  })
  .catch(error => {
      console.error('Error:', error);
      alert(`An error occurred while triggering the webhook: ${error.message}`);
  });
});
