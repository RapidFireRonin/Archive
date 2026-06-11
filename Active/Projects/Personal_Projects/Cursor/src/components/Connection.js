import React from 'react';

function Connection({ start, end }) {
  return (
    <svg className="connection">
      <line
        x1={start.x + 50}
        y1={start.y + 50}
        x2={end.x + 50}
        y2={end.y + 50}
        style={{ stroke: 'black', strokeWidth: 2 }}
      />
    </svg>
  );
}

export default Connection;