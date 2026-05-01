import React from 'react';
import { Box, IconButton, Tooltip, useColorModeValue } from '@chakra-ui/react';
import { FaCogs, FaBookOpen } from 'react-icons/fa';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

interface ToggleProps {
  viewMode: 'story' | 'mechanics';
  setViewMode: (mode: 'story' | 'mechanics') => void;
}

export const FloatingSystemToggle = ({ viewMode, setViewMode }: ToggleProps) => {
  const toggle = () => setViewMode(viewMode === 'story' ? 'mechanics' : 'story');
  
  return (
    <Box position="fixed" bottom="30px" right="30px" zIndex={9999}>
      <Tooltip label={viewMode === 'story' ? "Reveal System Mechanics" : "Return to Story Mode"} placement="left" hasArrow>
        <MotionBox
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.9 }}
        >
          <IconButton
            aria-label="Toggle System View"
            icon={viewMode === 'story' ? <FaCogs /> : <FaBookOpen />}
            onClick={toggle}
            size="lg"
            isRound
            bg={viewMode === 'story' ? "blackAlpha.800" : "pink.600"}
            color={viewMode === 'story' ? "cyan.400" : "white"}
            border="2px solid"
            borderColor={viewMode === 'story' ? "cyan.500" : "pink.200"}
            boxShadow="0 0 20px rgba(0,0,0,0.5)"
            _hover={{
              bg: viewMode === 'story' ? "black" : "pink.500",
              boxShadow: viewMode === 'story' ? "0 0 25px cyan" : "0 0 25px pink"
            }}
          />
        </MotionBox>
      </Tooltip>
    </Box>
  );
};