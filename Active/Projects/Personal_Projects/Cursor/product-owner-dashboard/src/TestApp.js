import React from 'react';
import { ChakraProvider, Box, Text } from '@chakra-ui/react';
import { HashRouter as Router, Routes, Route, Link } from 'react-router-dom';

const Home = () => <Text>Home Page</Text>;
const About = () => <Text>About Page</Text>;

const TestApp = () => {
  return (
    <ChakraProvider>
      <Router>
        <Box p={4}>
          <nav>
            <Link to="/">Home</Link> | <Link to="/about">About</Link>
          </nav>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/about" element={<About />} />
          </Routes>
        </Box>
      </Router>
    </ChakraProvider>
  );
};

export default TestApp;