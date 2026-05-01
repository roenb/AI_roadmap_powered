"use client";
import React, { useState, useCallback } from "react";
import {
  Box,
  FormControl,
  FormLabel,
  Input,
  Textarea,
  Wrap,
  WrapItem,
  Tag,
  TagLabel,
  TagCloseButton,
  Flex,
  Icon,
  Tooltip,
} from "@chakra-ui/react";
import { MdInfoOutline } from "react-icons/md";

interface InputWithChipsProps {
  label: string;
  tooltip: string;
  placeholder: string;
  value: string;
  onChange: (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
  ) => void;
  options?: string[];
  isTextarea?: boolean;
  isRequired?: boolean;
  colorScheme?: string;
}

/**
 * A reusable form control component that converts comma-separated string input into visual chips.
 * It includes helper tags for quick input selection.
 */
const InputWithChips: React.FC<InputWithChipsProps> = ({
  label,
  tooltip,
  placeholder,
  value,
  onChange,
  options,
  isTextarea = false,
  isRequired = false,
  colorScheme = "blue",
}) => {
  // Coerce string to array for chip display
  const valueArray = React.useMemo(
    () =>
      (value as string)
        .split(",")
        .map((v) => v.trim())
        .filter(Boolean),
    [value],
  );

  const handleChipClick = useCallback(
    (chipValue) => {
      if (!valueArray.includes(chipValue)) {
        // Append the new chip value to the existing string, separated by a comma
        const newValue =
          valueArray.length > 0 ? `${value}, ${chipValue}` : chipValue;
        // FIX: Corrected type assertion to use HTMLTextAreaElement | HTMLInputElement
        onChange({ target: { value: newValue } } as React.ChangeEvent<
          HTMLTextAreaElement | HTMLInputElement
        >);
      }
    },
    [value, onChange, valueArray],
  );

  const handleRemoveChip = useCallback(
    (chipValueToRemove) => {
      // Rebuild the string excluding the removed chip's value
      const newValue = valueArray
        .filter((v) => v !== chipValueToRemove)
        .join(", ");
      // FIX: Corrected type assertion to use HTMLTextAreaElement | HTMLInputElement
      onChange({ target: { value: newValue } } as React.ChangeEvent<
        HTMLTextAreaElement | HTMLInputElement
      >);
    },
    [value, onChange, valueArray],
  );

  return (
    <FormControl isRequired={isRequired}>
      <Flex align="center">
        <FormLabel marginBottom="0">{label}</FormLabel>
        <Tooltip label={tooltip} fontSize="md" placement="top" hasArrow>
          <Box as="span" marginLeft="2">
            <Icon as={MdInfoOutline} color="gray.500" />
          </Box>
        </Tooltip>
      </Flex>
      <Box
        borderWidth="1px"
        borderRadius="md"
        p={2}
        minH={isTextarea ? "80px" : "40px"}
        onClick={() => document.getElementById(`${label}-input`)?.focus()}
      >
        <Wrap spacing={2} mb={1}>
          {valueArray.map((chip) => (
            <WrapItem key={chip}>
              <Tag
                size="md"
                borderRadius="full"
                variant="solid"
                colorScheme={chip === "None" ? "gray" : colorScheme}
              >
                <TagLabel>{chip}</TagLabel>
                <TagCloseButton onClick={() => handleRemoveChip(chip)} />
              </Tag>
            </WrapItem>
          ))}
        </Wrap>
        {isTextarea ? (
          <Textarea
            id={`${label}-input`}
            value={value}
            onChange={onChange}
            placeholder={valueArray.length === 0 ? placeholder : ""}
            border="none"
            _focus={{ boxShadow: "none" }}
            minH="unset"
            p={0}
            resize="none"
          />
        ) : (
          <Input
            id={`${label}-input`}
            value={value}
            onChange={onChange}
            placeholder={valueArray.length === 0 ? placeholder : ""}
            border="none"
            _focus={{ boxShadow: "none" }}
            p={0}
          />
        )}
      </Box>
      {options && options.length > 0 && (
        <Wrap mt={2}>
          {options
            .filter((option) => !valueArray.includes(option))
            .map((option) => (
              <WrapItem key={option}>
                <Tag
                  size="sm"
                  variant="outline"
                  colorScheme={option === "None" ? "gray" : colorScheme}
                  cursor="pointer"
                  onClick={() => handleChipClick(option)}
                >
                  <TagLabel>{option}</TagLabel>
                </Tag>
              </WrapItem>
            ))}
        </Wrap>
      )}
    </FormControl>
  );
};

export default InputWithChips;
