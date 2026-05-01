import React from "react";
import { Box, Text } from "@chakra-ui/react";

interface Benefit {
  key: string;
  value: string;
}

interface BenefitListProps {
  benefits: Record<string, string>;
}

const BenefitList: React.FC<BenefitListProps> = ({ benefits }) => {
  return (
    <Box>
      {Object.entries(benefits).map(([key, value]) => (
        <Text key={key} fontSize="sm" color="gray.600">
          {key}: {value}
        </Text>
      ))}
    </Box>
  );
};

export default BenefitList;
