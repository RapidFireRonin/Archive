import React, { useState } from 'react';
import Agent from './Agent';
import Connection from './Connection';
import { callClaudeAPI } from '../services/claudeApi';

function ChatbotCanvas() {
  const [agents, setAgents] = useState([]);
  const [connections, setConnections] = useState([]);
  const [connectingFrom, setConnectingFrom] = useState(null);
  const [output, setOutput] = useState('');

  const addAgent = () => {
    const name = prompt('Enter agent name:');
    if (name) {
      setAgents([...agents, { id: Date.now(), name, position: { x: 100, y: 100 }, prompt: '', input: '', output: '' }]);
    }
  };

  const moveAgent = (id, newPosition) => {
    setAgents(agents.map(agent => 
      agent.id === id ? { ...agent, position: newPosition } : agent
    ));
  };

  const setPrompt = (id, prompt) => {
    setAgents(agents.map(agent => 
      agent.id === id ? { ...agent, prompt } : agent
    ));
  };

  const startConnection = (fromId) => {
    setConnectingFrom(fromId);
  };

  const handleDrop = (e) => {
    const agentId = parseInt(e.dataTransfer.getData('text/plain'));
    const newPosition = { x: e.clientX, y: e.clientY };
    moveAgent(agentId, newPosition);
  };

  const handleCanvasClick = (e) => {
    if (connectingFrom) {
      const toAgent = agents.find(agent => 
        e.clientX >= agent.position.x && 
        e.clientX <= agent.position.x + 100 && 
        e.clientY >= agent.position.y && 
        e.clientY <= agent.position.y + 100
      );

      if (toAgent && toAgent.id !== connectingFrom) {
        setConnections([...connections, { from: connectingFrom, to: toAgent.id }]);
      }
      setConnectingFrom(null);
    }
  };

  const runSetup = async () => {
    let finalOutput = '';
    for (const agent of agents) {
      if (!agent.input) {
        agent.input = agent.prompt;
      }
      try {
        const response = await callClaudeAPI(agent.input);
        agent.output = response;
        finalOutput += `${agent.name}: ${response}\n\n`;
        
        const outgoingConnections = connections.filter(conn => conn.from === agent.id);
        for (const conn of outgoingConnections) {
          const targetAgent = agents.find(a => a.id === conn.to);
          if (targetAgent) {
            targetAgent.input = response;
          }
        }
      } catch (error) {
        console.error(`Error processing agent ${agent.name}:`, error);
        finalOutput += `Error processing agent ${agent.name}\n\n`;
      }
    }
    setOutput(finalOutput);
    setAgents([...agents]); // Trigger re-render
  };

  return (
    <div>
      <div 
        className="canvas"
        onDragOver={(e) => e.preventDefault()}
        onDrop={handleDrop}
        onClick={handleCanvasClick}
      >
        {agents.map(agent => (
          <Agent 
            key={agent.id} 
            {...agent} 
            onMove={moveAgent}
            onPromptSet={setPrompt}
            onConnect={startConnection}
          />
        ))}
        {connections.map((conn, index) => (
          <Connection 
            key={index}
            start={agents.find(a => a.id === conn.from).position}
            end={agents.find(a => a.id === conn.to).position}
          />
        ))}
        <button onClick={addAgent} style={{ position: 'absolute', top: 10, right: 10 }}>Add Agent</button>
      </div>
      <button onClick={runSetup}>Run Setup</button>
      <div className="output-box">
        <h3>Final Output:</h3>
        <pre>{output}</pre>
      </div>
    </div>
  );
}

export default ChatbotCanvas;