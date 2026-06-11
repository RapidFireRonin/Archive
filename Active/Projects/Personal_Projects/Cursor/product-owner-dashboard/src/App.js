import React from 'react';
import { ChakraProvider, CSSReset } from '@chakra-ui/react';
import { HashRouter as Router, Routes, Route } from 'react-router-dom';
import ProductOwnerDashboard from './ProductOwnerDashboard';
import Timeline from './Timeline';

const App = () => {
  return (
    <ChakraProvider>
      <CSSReset />
      <Router>
        <Routes>
          <Route path="/" element={<ProductOwnerDashboard />} />
          <Route path="/timeline" element={<Timeline />} />
        </Routes>
      </Router>
    </ChakraProvider>
  );
};

export default App;