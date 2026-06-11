import React, { useState, useEffect } from 'react';
import { Box, VStack, Heading, Text, Button, Flex, useColorModeValue } from '@chakra-ui/react';
import { Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Line } from 'react-chartjs-2';

const MotionBox = motion(Box);

const Timeline = () => {
  const [metrics, setMetrics] = useState({});
  const [currentMetric, setCurrentMetric] = useState(""); // Initialize currentMetric with a default value
  const bgColor = useColorModeValue('gray.100', 'gray.900');
  const textColor = useColorModeValue('gray.800', 'white');

  useEffect(() => {
    const savedMetrics = localStorage.getItem('productMetrics');
    if (savedMetrics) setMetrics(JSON.parse(savedMetrics));
  }, []);

  const getMetricData = (metricType) => {
    return metrics[metricType] || [];
  };

  const chartData = {
    labels: getMetricData(currentMetric).map(m => new Date(m.date).toLocaleDateString()),
    datasets: [{
      label: currentMetric,
      data: getMetricData(currentMetric).map(m => m.value),
      borderColor: 'rgb(75, 192, 192)',
      tension: 0.1
    }]
  };

  const chartOptions = {
    responsive: true,
    plugins: {
      legend: { position: 'top' },
      title: { display: true, text: `${currentMetric.charAt(0).toUpperCase() + currentMetric.slice(1)} Over Time` },
    },
    animation: {
      duration: 2000,
      easing: 'easeInOutQuart',
    },
  };

  return (
    <Box maxWidth="1200px" margin="auto" padding={5} bg={bgColor} color={textColor}>
      <VStack spacing={6} align="stretch">
        <Heading as="h1" size="xl" textAlign="center">Metric Timeline</Heading>
        
        <Flex justifyContent="space-between" alignItems="center">
          <Text fontSize="lg" fontWeight="bold">Current Metric: {currentMetric}</Text>
          <Link to="/">
            <Button colorScheme="teal">Back to Dashboard</Button>
          </Link>
        </Flex>

        <AnimatePresence>
          <MotionBox
            key={currentMetric}
            initial={{ opacity: 0, y: 50 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -50 }}
            transition={{ duration: 0.5 }}
          >
            <Box height="400px">
              <Line options={chartOptions} data={chartData} />
            </Box>
          </MotionBox>
        </AnimatePresence>

        <Flex justifyContent="center" wrap="wrap" gap={4}>
          {Object.keys(metrics).map(metric => (
            <MotionBox
              key={metric}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              <Button
                onClick={() => setCurrentMetric(metric)}
                colorScheme={metric === currentMetric ? "teal" : "gray"}
              >
                {metric.charAt(0).toUpperCase() + metric.slice(1)}
              </Button>
            </MotionBox>
          ))}
        </Flex>

        <Text fontSize="md" textAlign="center">
          This timeline showcases the progression of our key metrics over time. 
          Click on different metrics to see their individual trends and patterns.
        </Text>
      </VStack>
    </Box>
  );
};

export default Timeline;
