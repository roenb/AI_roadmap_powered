// src/components/ErrorBoundary.jsx
import React from "react";
import {
  Box,
  Heading,
  Text,
  Button,
  VStack,
  Icon,
  useColorModeValue,
  Center,
} from "@chakra-ui/react";
import { MdErrorOutline } from "react-icons/md";

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error("Uncaught error:", error, errorInfo);
    this.setState({ errorInfo });
  }

  render() {
    if (this.state.hasError) {
      return (
        <ErrorFallback
          error={this.state.error}
          errorInfo={this.state.errorInfo}
        />
      );
    }

    return this.props.children;
  }
}

const ErrorFallback = ({ error, errorInfo }) => {
  // Hoist useColorModeValue calls to the top level of the functional component
  const bgColor = useColorModeValue("red.50", "red.900");
  const textColor = useColorModeValue("red.700", "red.100");
  const headingColor = useColorModeValue("red.600", "red.200");
  const outerBg = useColorModeValue("gray.100", "gray.900");
  const errorDetailsBg = useColorModeValue("red.100", "red.800");
  const borderColor = useColorModeValue("red.200", "red.700");

  return (
    <Center minH="100vh" bg={outerBg} p={4}>
      <VStack
        spacing={6}
        bg={bgColor}
        p={{ base: 6, md: 10 }}
        borderRadius="lg"
        boxShadow="xl"
        textAlign="center"
        maxW="lg"
        borderWidth="1px"
        borderColor={borderColor}
      >
        <Icon as={MdErrorOutline} w={16} h={16} color={headingColor} />
        <Heading as="h1" size="xl" color={headingColor}>
          Oops! Something went wrong.
        </Heading>
        <Text color={textColor}>
          We encountered an unexpected error. Please try refreshing the page, or
          contact support if the problem persists.
        </Text>

        {process.env.NODE_ENV === "development" && error && (
          <Box
            textAlign="left"
            maxW="full"
            overflowX="auto"
            p={3}
            bg={errorDetailsBg}
            borderRadius="md"
          >
            <Text fontWeight="bold" fontSize="md" color={textColor}>
              Error Details (Development Mode):
            </Text>
            <Text
              as="pre"
              fontSize="sm"
              mt={2}
              whiteSpace="pre-wrap"
              wordBreak="break-all"
              color={textColor}
            >
              {error.toString()}
            </Text>
            {errorInfo && (
              <Text
                as="pre"
                fontSize="sm"
                mt={2}
                whiteSpace="pre-wrap"
                wordBreak="break-all"
                color={textColor}
              >
                Component Stack:
                {errorInfo.componentStack}
              </Text>
            )}
          </Box>
        )}
        <Button colorScheme="red" onClick={() => window.location.reload()}>
          Refresh Page
        </Button>
      </VStack>
    </Center>
  );
};

export default ErrorBoundary;
