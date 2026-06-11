import React, { useState } from 'react';

function Agent({ id, name, position, prompt, input, output, onMove, onPromptSet, onConnect }) {
  const [showDetails, setShowDetails] = useState(false);

  const handleDragStart = (e) => {
    e.dataTransfer.setData('text/plain', id);
  };

  const handleContextMenu = (e) => {
    e.preventDefault();
    const newPrompt = prompt('Set prompt for this agent:', prompt);
    if (newPrompt !== null) {
      onPromptSet(id, newPrompt);
    }
  };

  const toggleDetails = () => {
    setShowDetails(!showDetails);
  };

  return (
    <div
      className="agent"
      style={{
        left: position.x,
        top: position.y,
      }}
      draggable
      onDragStart={handleDragStart}
      onContextMenu={handleContextMenu}
    >
      <h3>{name}</h3>
      <button onClick={() => onConnect(id)}>+</button>
      <button onClick={toggleDetails}>Details</button>
      {showDetails && (
        <div>
          <p><strong>Prompt:</strong> {prompt}</p>
          <p><strong>Input:</strong> {input}</p>
          <p><strong>Output:</strong> {output}</p>
        </div>
      )}
    </div>
  );
}

export default Agent;