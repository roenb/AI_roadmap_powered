import React from 'react';
import { Box, useColorModeValue } from '@chakra-ui/react';
import { motion } from 'framer-motion';
import { 
  ResponsiveContainer, 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  Tooltip as RechartsTooltip, 
  ReferenceLine, 
  CartesianGrid 
} from 'recharts';

// [FIX] Use Framer Motion v10 compatible syntax
const MotionBox = motion(Box);

type ForecastNarrativeChartProps = {
  stageId: number;
};

export const ForecastNarrativeChart: React.FC<ForecastNarrativeChartProps> = ({ stageId }) => {
  const textColor = useColorModeValue('gray.400', 'gray.500');
  const gridColor = useColorModeValue('whiteAlpha.200', 'whiteAlpha.100');

  // Mock data simulation based on stageId inputs
  const data = Array.from({ length: 12 }, (_, i) => ({
    month: `M${i + 1}`,
    legacy: 10 + i * 2, // Linear linear growth
    ai: 10 + Math.pow(i, 2) * (stageId > 1 ? 0.8 : 0.2), // Exponential growth
  }));

  return (
    <MotionBox
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.8 }}
      w="100%"
      h="350px"
      bg="whiteAlpha.50"
      borderRadius="xl"
      p={6}
      border="1px solid"
      borderColor="whiteAlpha.200"
    >
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
          <XAxis 
            dataKey="month" 
            stroke={textColor} 
            fontSize={12} 
            tickLine={false} 
            axisLine={false} 
          />
          <YAxis 
            stroke={textColor} 
            fontSize={12} 
            tickLine={false} 
            axisLine={false} 
          />
          <RechartsTooltip
            contentStyle={{ 
              backgroundColor: '#000', 
              border: '1px solid #333', 
              borderRadius: '8px',
              color: '#fff'
            }}
            itemStyle={{ color: '#fff' }}
          />
          <ReferenceLine y={80} stroke="red" strokeDasharray="3 3" label="Break Point" />
          <Line 
            type="monotone" 
            dataKey="legacy" 
            stroke="#718096" 
            strokeWidth={2} 
            dot={false} 
            name="Linear Operations" 
          />
          <Line 
            type="monotone" 
            dataKey="ai" 
            stroke="#0BC5EA" 
            strokeWidth={3} 
            dot={{ r: 4, fill: '#0BC5EA', strokeWidth: 0 }} 
            activeDot={{ r: 6 }}
            name="AI Velocity"
          />
        </LineChart>
      </ResponsiveContainer>
    </MotionBox>
  );
};

export default ForecastNarrativeChart;