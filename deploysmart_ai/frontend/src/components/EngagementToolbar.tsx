import React from "react";
import { Flex, IconButton, Tooltip, VStack, Text, Box } from "@chakra-ui/react";
import { FaShareAlt, FaDownload, FaShieldAlt, FaTerminal } from "react-icons/fa";

export const EngagementToolbar = () => {
  return (
    <Flex 
      direction="column" 
      gap={4} 
      p={3} 
      className="vos-glass" 
      borderRadius="2xl" 
      boxShadow="0 10px 30px rgba(0,0,0,0.5)"
      border="1px solid"
      borderColor="whiteAlpha.200"
    >
      <VStack spacing={3}>
        <Tooltip label="Share Invariant" placement="right" hasArrow>
          <IconButton 
            aria-label="Share" 
            icon={<FaShareAlt />} 
            variant="ghost" 
            size="md"
            color="whiteAlpha.600" 
            _hover={{ color: "brand.neonPink", bg: "whiteAlpha.100" }} 
          />
        </Tooltip>
        
        <Tooltip label="Download Audit" placement="right" hasArrow>
          <IconButton 
            aria-label="Download" 
            icon={<FaDownload />} 
            variant="ghost" 
            size="md"
            color="whiteAlpha.600" 
            _hover={{ color: "brand.electricBlue", bg: "whiteAlpha.100" }} 
          />
        </Tooltip>

        <Box w="full" h="1px" bg="whiteAlpha.200" />

        <Tooltip label="System Status" placement="right" hasArrow>
          <IconButton 
            aria-label="Security" 
            icon={<FaShieldAlt />} 
            variant="ghost" 
            size="md"
            color="whiteAlpha.600" 
            _hover={{ color: "status.high", bg: "whiteAlpha.100" }} 
          />
        </Tooltip>

        <Tooltip label="Command Interface" placement="right" hasArrow>
          <IconButton 
            aria-label="Terminal" 
            icon={<FaTerminal />} 
            variant="ghost" 
            size="md"
            color="whiteAlpha.600" 
            _hover={{ color: "cyan.400", bg: "whiteAlpha.100" }} 
          />
        </Tooltip>
      </VStack>
      
      <Box mt={2} textAlign="center">
        <Text fontSize="8px" fontWeight="bold" color="brand.neonPink" transform="rotate(-90deg)" whiteSpace="nowrap">
          MAG_ACTIVE
        </Text>
      </Box>
    </Flex>
  );
};