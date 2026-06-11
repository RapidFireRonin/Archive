import React, { useState, useEffect } from 'react';
import { Box, VStack, HStack, Heading, Text, Input, Select, Button, Flex, Stat, StatLabel, StatNumber, StatHelpText, StatArrow, Grid, GridItem, useToast, Tabs, TabList, TabPanels, Tab, TabPanel, Modal, ModalOverlay, ModalContent, ModalHeader, ModalFooter, ModalBody, ModalCloseButton, useDisclosure } from '@chakra-ui/react';
import { Line, Bar, Radar, Doughnut } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, BarElement, RadialLinearScale, ArcElement, Title, Tooltip, Legend, Filler } from 'chart.js';
import { motion, AnimatePresence } from 'framer-motion';
import { Link } from 'react-router-dom';
import { saveAs } from 'file-saver';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, RadialLinearScale, ArcElement, Title, Tooltip, Legend, Filler);

const MotionBox = motion(Box);

const metricConfig = {
  revenue: { label: 'Revenue', defaultUnit: '$', description: 'Total income generated from product sales and services.' },
  userAcquisition: { label: 'User Acquisition', defaultUnit: 'users', description: 'Number of new users or customers gained.' },
  customerSatisfaction: { label: 'Customer Satisfaction', defaultUnit: '/10', description: 'Average rating of customer satisfaction surveys.' },
  productUsage: { label: 'Product Usage', defaultUnit: 'hours', description: 'Total time users spend interacting with the product.' },
  teamVelocity: { label: 'Team Velocity', defaultUnit: 'story points', description: 'Amount of work completed by the development team in a sprint.' },
};

const getColor = (metric, alpha = 1) => {
  const colors = {
    revenue: `rgba(255, 99, 132, ${alpha})`,
    userAcquisition: `rgba(54, 162, 235, ${alpha})`,
    customerSatisfaction: `rgba(255, 206, 86, ${alpha})`,
    productUsage: `rgba(75, 192, 192, ${alpha})`,
    teamVelocity: `rgba(153, 102, 255, ${alpha})`,
  };
  return colors[metric] || `rgba(0, 0, 0, ${alpha})`;
};


const ProductOwnerDashboard = () => {
  const [metrics, setMetrics] = useState({
    revenue: [],
    userAcquisition: [],
    customerSatisfaction: [],
    productUsage: [],
    teamVelocity: [],
  });
  const [currentMetric, setCurrentMetric] = useState('revenue');
  const [currentValue, setCurrentValue] = useState('');
  const [timeframe, setTimeframe] = useState('all');
  const [units, setUnits] = useState(Object.fromEntries(Object.entries(metricConfig).map(([key, value]) => [key, value.defaultUnit])));
  const toast = useToast();
  const { isOpen, onOpen, onClose } = useDisclosure();

  useEffect(() => {
    const savedMetrics = localStorage.getItem('productMetrics');
    const savedUnits = localStorage.getItem('metricUnits');
    if (savedMetrics) setMetrics(JSON.parse(savedMetrics));
    if (savedUnits) setUnits(JSON.parse(savedUnits));
  }, []);

  const addMetric = () => {
    if (currentValue) {
      const newMetrics = {
        ...metrics,
        [currentMetric]: [
          ...metrics[currentMetric],
          { date: new Date().toISOString(), value: parseFloat(currentValue) }
        ]
      };
      setMetrics(newMetrics);
      localStorage.setItem('productMetrics', JSON.stringify(newMetrics));
      setCurrentValue('');
      toast({
        title: "Metric added",
        description: `New ${metricConfig[currentMetric].label} metric has been added.`,
        status: "success",
        duration: 3000,
        isClosable: true,
      });
    }
  };

  const updateUnit = (metric, newUnit) => {
    const updatedUnits = { ...units, [metric]: newUnit };
    setUnits(updatedUnits);
    localStorage.setItem('metricUnits', JSON.stringify(updatedUnits));
  };

  const getFilteredMetrics = (metricType) => {
    const now = new Date();
    return metrics[metricType].filter(m => {
      const date = new Date(m.date);
      switch (timeframe) {
        case 'week': return now - date <= 7 * 24 * 60 * 60 * 1000;
        case 'month': return now - date <= 30 * 24 * 60 * 60 * 1000;
        case 'quarter': return now - date <= 90 * 24 * 60 * 60 * 1000;
        default: return true;
      }
    });
  };

  const getLatestMetric = (metricType) => {
    const filteredMetrics = getFilteredMetrics(metricType);
    return filteredMetrics.length > 0 ? filteredMetrics[filteredMetrics.length - 1].value : 0;
  };

  const getMetricGrowth = (metricType) => {
    const filteredMetrics = getFilteredMetrics(metricType);
    if (filteredMetrics.length < 2) return 0;
    const latest = filteredMetrics[filteredMetrics.length - 1].value;
    const previous = filteredMetrics[filteredMetrics.length - 2].value;
    return ((latest - previous) / previous) * 100;
  };

  const lineChartData = {
    labels: getFilteredMetrics(currentMetric).map(m => new Date(m.date).toLocaleDateString()),
    datasets: Object.keys(metrics).map(metric => ({
      label: `${metricConfig[metric].label} (${units[metric]})`,
      data: getFilteredMetrics(metric).map(m => m.value),
      borderColor: getColor(metric),
      backgroundColor: getColor(metric, 0.5),
      fill: false,
      tension: 0.4,
    })),
  };

  const barChartData = {
    labels: Object.keys(metrics).map(metric => `${metricConfig[metric].label} (${units[metric]})`),
    datasets: [{
      label: 'Latest Metrics',
      data: Object.keys(metrics).map(metric => getLatestMetric(metric)),
      backgroundColor: Object.keys(metrics).map(metric => getColor(metric, 0.5)),
    }],
  };

  const radarChartData = {
    labels: Object.keys(metrics).map(metric => `${metricConfig[metric].label} (${units[metric]})`),
    datasets: [{
      label: 'Current Performance',
      data: Object.keys(metrics).map(metric => getLatestMetric(metric)),
      backgroundColor: 'rgba(255, 99, 132, 0.2)',
      borderColor: 'rgb(255, 99, 132)',
      pointBackgroundColor: 'rgb(255, 99, 132)',
      pointBorderColor: '#fff',
      pointHoverBackgroundColor: '#fff',
      pointHoverBorderColor: 'rgb(255, 99, 132)'
    }],
  };

  const doughnutChartData = {
    labels: Object.keys(metrics).map(metric => `${metricConfig[metric].label} (${units[metric]})`),
    datasets: [{
      data: Object.keys(metrics).map(metric => getLatestMetric(metric)),
      backgroundColor: Object.keys(metrics).map(metric => getColor(metric, 0.5)),
    }],
  };

  const chartOptions = {
    responsive: true,
    plugins: {
      legend: { position: 'top' },
      title: { display: true, text: 'Product Metrics' },
    },
    animation: {
      duration: 2000,
      easing: 'easeInOutQuart',
    },
  };

  
  const exportData = () => {
    const csvContent = "data:text/csv;charset=utf-8," 
      + Object.keys(metrics).map(metric => 
        `${metric}\nDate,Value\n${metrics[metric].map(m => `${m.date},${m.value}`).join('\n')}\n\n`
      ).join('');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "product_metrics.csv");
    document.body.appendChild(link);
    link.click();
  };

  const exportCharts = () => {
    const canvas = document.querySelector('canvas');
    canvas.toBlob(function(blob) {
      saveAs(blob, "product_metrics_chart.png");
    });
  };

  return (
    <Box maxWidth="1200px" margin="auto" padding={5}>
      <VStack spacing={6} align="stretch">
        <Heading as="h1" size="xl" textAlign="center">Interactive Product Dashboard</Heading>
        
        <Flex justifyContent="space-between" alignItems="center">
          <Select 
            value={timeframe}
            onChange={(e) => setTimeframe(e.target.value)}
            width="200px"
          >
            <option value="all">All Time</option>
            <option value="week">Last Week</option>
            <option value="month">Last Month</option>
            <option value="quarter">Last Quarter</option>
          </Select>
          <Text fontSize="lg" fontWeight="bold">Timeframe: {timeframe === 'all' ? 'All Time' : `Last ${timeframe}`}</Text>
          <Button onClick={onOpen}>Set Units</Button>
          <Button onClick={exportData}>Export Data</Button>
          <Button onClick={exportCharts}>Export Charts</Button>
          <Link to="/timeline">
            <Button colorScheme="teal">View Timeline</Button>
          </Link>
        </Flex>

        <Grid templateColumns="repeat(5, 1fr)" gap={4}>
          <AnimatePresence>
            {Object.keys(metrics).map((metric) => (
              <GridItem key={metric}>
                <MotionBox
                  initial={{ opacity: 0, y: 50 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -50 }}
                  transition={{ duration: 0.5 }}
                >
                  <Stat>
                    <StatLabel>{metricConfig[metric].label}</StatLabel>
                    <StatNumber>{getLatestMetric(metric).toLocaleString()} {units[metric]}</StatNumber>
                    <StatHelpText>
                      <StatArrow type={getMetricGrowth(metric) >= 0 ? 'increase' : 'decrease'} />
                      {getMetricGrowth(metric).toFixed(2)}%
                    </StatHelpText>
                  </Stat>
                </MotionBox>
              </GridItem>
            ))}
          </AnimatePresence>
        </Grid>

        <Grid templateColumns="repeat(3, 1fr)" gap={6}>
          <GridItem colSpan={1}>
            <VStack spacing={3}>
              <Select 
                value={currentMetric}
                onChange={(e) => setCurrentMetric(e.target.value)}
              >
                {Object.keys(metrics).map(metric => (
                  <option key={metric} value={metric}>{metricConfig[metric].label}</option>
                ))}
              </Select>
              <Input 
                placeholder={`Enter value (${units[currentMetric]})`}
                type="number"
                value={currentValue}
                onChange={(e) => setCurrentValue(e.target.value)}
              />
              <Button colorScheme="blue" onClick={addMetric}>Add Metric</Button>
            </VStack>
          </GridItem>
          <GridItem colSpan={2}>
            <Box height="300px">
              <Line options={chartOptions} data={lineChartData} />
            </Box>
          </GridItem>
        </Grid>
        
        <Tabs isFitted variant="enclosed">
          <TabList mb="1em">
            <Tab>Bar Chart</Tab>
            <Tab>Radar Chart</Tab>
            <Tab>Doughnut Chart</Tab>
          </TabList>
          <TabPanels>
            <TabPanel>
              <Box height="400px">
                <Bar options={chartOptions} data={barChartData} />
              </Box>
            </TabPanel>
            <TabPanel>
              <Box height="400px">
                <Radar data={radarChartData} options={chartOptions} />
              </Box>
            </TabPanel>
            <TabPanel>
              <Box height="400px">
                <Doughnut data={doughnutChartData} options={chartOptions} />
              </Box>
            </TabPanel>
          </TabPanels>
        </Tabs>
      </VStack>

      <Modal isOpen={isOpen} onClose={onClose}>
        <ModalOverlay />
        <ModalContent>
          <ModalHeader>Set Metric Units</ModalHeader>
          <ModalCloseButton />
          <ModalBody>
            {Object.keys(metrics).map(metric => (
              <HStack key={metric} mb={3}>
                <Text>{metricConfig[metric].label}:</Text>
                <Input 
                  value={units[metric]} 
                  onChange={(e) => updateUnit(metric, e.target.value)}
                  placeholder="Enter unit"
                />
              </HStack>
            ))}
          </ModalBody>
          <ModalFooter>
            <Button colorScheme="blue" mr={3} onClick={onClose}>
              Close
            </Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </Box>
  );
};

export default ProductOwnerDashboard;